import SwiftUI
import AppKit
import WebKit
import UniformTypeIdentifiers

extension Notification.Name {
    static let scratchCodexEditorCommand = Notification.Name("ScratchCodexEditorCommand")
}

@main
struct ScratchCodexApp: App {
    @StateObject private var model = ScratchCodexModel()

    var body: some Scene {
        WindowGroup {
            ContentView()
                .environmentObject(model)
                .frame(minWidth: 1180, minHeight: 760)
        }
        .windowStyle(.titleBar)
        .commands {
            CommandGroup(replacing: .newItem) {
                Button("Open Python...") {
                    model.openPythonFile()
                }
                .keyboardShortcut("o", modifiers: [.command])

                Button("Open SB3...") {
                    model.openSB3File()
                }
                .keyboardShortcut("o", modifiers: [.command, .shift])
            }
        }
    }
}

final class ScratchCodexModel: ObservableObject {
    @Published var sourceCode: String = Samples.funGame
    @Published var console: [ConsoleLine] = [
        ConsoleLine(kind: .info, message: "ScratchCodex ready. Compile a Python DSL file to create an SB3 preview.")
    ]
    @Published var status: String = "Ready"
    @Published var selectedPage: AppPage = .code
    @Published var currentSB3Path: String?
    @Published var currentPythonPath: String?
    @Published var projectSummary: ProjectSummary?
    @Published var askPrompt: String = ""
    @Published var isBusy: Bool = false
    @Published var previewToken = UUID()
    @Published var editorURL = URL(string: "about:blank")!
    @Published var bridgeStatus = "Codex tools ready"

    let paths = AppPaths()
    private var editorServer: Process?
    private var editorServerURL: URL?
    private var editorServerRoot: URL?
    private var currentProjectURL: URL?
    private var isCommandPolling = false
    private var processedCommandIDs = Set<String>()

    init() {
        _ = paths.ensureWorkspace()
        editorServerURL = startEditorServer()
        editorURL = editorServerURL ?? paths.editorHTML
        log(.info, "Project root: \(paths.projectRoot.path)")
        log(.info, "Engine root: \(paths.engineRoot.path)")
        log(.info, "Editor: \(editorURL.absoluteString)")
        loadMostRecentProjectIfAvailable()
        refreshToolStatus()
        startAppCommandBridge()
    }

    var currentSB3URL: URL? {
        guard let currentSB3Path else { return nil }
        return URL(fileURLWithPath: currentSB3Path)
    }

    func startEditorServer() -> URL? {
        guard paths.fileManager.fileExists(atPath: paths.turboWarpRoot.path) else {
            return nil
        }
        guard let serverRoot = prepareEditorServerRoot() else {
            log(.error, "Could not prepare local editor server root.")
            return nil
        }
        editorServerRoot = serverRoot
        for _ in 0..<20 {
            let port = Int.random(in: 18000..<24000)
            let process = Process()
            process.executableURL = URL(fileURLWithPath: "/usr/bin/env")
            process.arguments = [
                "python3",
                "-m",
                "http.server",
                "\(port)",
                "--bind",
                "127.0.0.1",
                "--directory",
                serverRoot.path
            ]
            process.standardOutput = Pipe()
            process.standardError = Pipe()
            do {
                try process.run()
                Thread.sleep(forTimeInterval: 0.15)
                guard process.isRunning else { continue }
                editorServer = process
                log(.info, "Serving local TurboWarp from \(serverRoot.path)")
                return URL(string: "http://127.0.0.1:\(port)/editor.html")
            } catch {
                continue
            }
        }
        log(.error, "Could not start local editor server.")
        return nil
    }

    func prepareEditorServerRoot() -> URL? {
        let root = paths.editorServerRoot
        do {
            if paths.fileManager.fileExists(atPath: root.path) {
                try paths.fileManager.removeItem(at: root)
            }
            try paths.fileManager.createDirectory(at: root, withIntermediateDirectories: true)
            try paths.fileManager.createDirectory(at: paths.projectsRoot, withIntermediateDirectories: true)
            let entries = try paths.fileManager.contentsOfDirectory(
                at: paths.turboWarpRoot,
                includingPropertiesForKeys: nil,
                options: [.skipsHiddenFiles]
            )
            for entry in entries {
                let destination = root.appendingPathComponent(entry.lastPathComponent)
                try paths.fileManager.createSymbolicLink(at: destination, withDestinationURL: entry)
            }
            try paths.fileManager.createDirectory(
                at: root.appendingPathComponent("projects", isDirectory: true),
                withIntermediateDirectories: true
            )
            return root
        } catch {
            log(.error, "Could not prepare editor files: \(error.localizedDescription)")
            return nil
        }
    }

    func refreshToolStatus() {
        Task { @MainActor in
            let result = runTool(["status"])
            if result.success {
                log(.success, "Compiler bridge online.")
            } else {
                log(.error, result.error ?? "Compiler bridge failed.")
            }
        }
    }

    func compileAndPreview() {
        guard !sourceCode.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            log(.error, "No source code to compile.")
            return
        }
        runBusy("Compiling") {
            let sourceURL = self.paths.workspace.appendingPathComponent("current_project.py")
            let outputURL = self.paths.workspace.appendingPathComponent("current_project.sb3")
            try self.sourceCode.write(to: sourceURL, atomically: true, encoding: .utf8)
            let result = self.runTool(["compile", "--input", sourceURL.path, "--output", outputURL.path])
            if !result.success {
                throw ScratchCodexError.tool(result.error ?? "Compile failed.")
            }
            self.currentPythonPath = sourceURL.path
            self.currentSB3Path = outputURL.path
            self.adoptProjectFile(from: outputURL, preferredName: sourceURL.deletingPathExtension().lastPathComponent)
            self.log(.success, "Compiled to \(outputURL.path)")
            self.inspectCurrentProject()
            self.loadCurrentProjectInTurboWarpEditor()
            self.previewToken = UUID()
            self.selectedPage = .preview
        }
    }

    func loadCurrentProjectInTurboWarpEditor() {
        guard let currentSB3Path else { return }
        if let projectURL = publishProjectForEditor(URL(fileURLWithPath: currentSB3Path)),
           let url = (editorServerURL ?? paths.editorHTML).withQueryItem(name: "project_url", value: projectURL.absoluteString) {
            editorURL = url
            log(.info, "Loaded generated SB3 into local TurboWarp editor.")
        } else {
            log(.warning, "Could not publish SB3 for local TurboWarp loading.")
        }
    }

    func loadProjectInTurboWarpEditor(_ projectURL: URL) -> Bool {
        currentProjectURL = projectURL
        currentSB3Path = projectURL.path
        if let publishedURL = publishProjectForEditor(projectURL),
           let url = (editorServerURL ?? paths.editorHTML).withQueryItem(name: "project_url", value: publishedURL.absoluteString) {
            editorURL = url
            log(.info, "Loaded \(projectURL.lastPathComponent) from ScratchCodex projects.")
            return true
        }
        return false
    }

    func publishProjectForEditor(_ sourceURL: URL) -> URL? {
        guard let editorServerURL, let editorServerRoot else { return nil }
        let projectsRoot = editorServerRoot.appendingPathComponent("projects", isDirectory: true)
        let outputURL = projectsRoot.appendingPathComponent("current_project.sb3")
        do {
            try paths.fileManager.createDirectory(at: projectsRoot, withIntermediateDirectories: true)
            if paths.fileManager.fileExists(atPath: outputURL.path) {
                try paths.fileManager.removeItem(at: outputURL)
            }
            try paths.fileManager.copyItem(at: sourceURL, to: outputURL)
            guard var components = URLComponents(url: editorServerURL, resolvingAgainstBaseURL: false) else {
                return nil
            }
            components.path = "/projects/current_project.sb3"
            components.queryItems = [
                URLQueryItem(name: "v", value: UUID().uuidString)
            ]
            components.fragment = nil
            return components.url
        } catch {
            log(.error, "Could not publish SB3: \(error.localizedDescription)")
            return nil
        }
    }

    func compileCurrentSynchronously() throws -> String {
        guard !sourceCode.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            throw ScratchCodexError.tool("No source code to compile.")
        }
        let sourceURL = paths.workspace.appendingPathComponent("current_project.py")
        let outputURL = paths.workspace.appendingPathComponent("current_project.sb3")
        let preferredProjectName = currentPythonPath.map {
            URL(fileURLWithPath: $0).deletingPathExtension().lastPathComponent
        } ?? "Project"
        try sourceCode.write(to: sourceURL, atomically: true, encoding: .utf8)
        let result = runTool(["compile", "--input", sourceURL.path, "--output", outputURL.path])
        if !result.success {
            throw ScratchCodexError.tool(result.error ?? "Compile failed.")
        }
        currentPythonPath = sourceURL.path
        currentSB3Path = outputURL.path
        adoptProjectFile(from: outputURL, preferredName: preferredProjectName)
        log(.success, "Compiled to \(outputURL.path)")
        inspectCurrentProject()
        loadCurrentProjectInTurboWarpEditor()
        return outputURL.path
    }

    func inspectCurrentProject() {
        guard let currentSB3Path else {
            log(.warning, "No SB3 loaded to inspect.")
            return
        }
        let result = runTool(["inspect", "--input", currentSB3Path])
        guard result.success, let data = result.rawData else {
            log(.error, result.error ?? "Inspect failed.")
            return
        }
        do {
            let summary = try JSONDecoder().decode(ProjectSummary.self, from: data)
            projectSummary = summary
            log(.info, "Project has \(summary.targetCount) targets and \(summary.blockCount) blocks.")
        } catch {
            log(.error, "Could not decode project summary: \(error.localizedDescription)")
        }
    }

    func decompileCurrentProject() {
        guard let currentSB3Path else {
            log(.warning, "No SB3 loaded to decompile.")
            return
        }
        runBusy("Decompiling") {
            let outputURL = self.paths.workspace.appendingPathComponent("decompiled_project.py")
            let result = self.runTool(["decompile", "--input", currentSB3Path, "--output", outputURL.path])
            if !result.success {
                throw ScratchCodexError.tool(result.error ?? "Decompile failed.")
            }
            let code = try String(contentsOf: outputURL, encoding: .utf8)
            self.sourceCode = code
            self.currentPythonPath = outputURL.path
            self.log(.success, "Decompiled to \(outputURL.path)")
            self.selectedPage = .code
        }
    }

    func restartPreview() {
        previewToken = UUID()
        selectedPage = .preview
        log(.info, "Reloading preview.")
    }

    func sendAskCodex() {
        let prompt = askPrompt.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !prompt.isEmpty else {
            log(.warning, "Ask Codex prompt is empty.")
            return
        }
        var args = ["ask", "--prompt", prompt]
        if let currentSB3Path {
            args += ["--sb3", currentSB3Path]
        }
        if let currentPythonPath {
            args += ["--project", currentPythonPath]
        }
        let codeURL = paths.workspace.appendingPathComponent("ask_context.py")
        try? sourceCode.write(to: codeURL, atomically: true, encoding: .utf8)
        args += ["--code", codeURL.path]
        let result = runTool(args)
        if result.success {
            askPrompt = ""
            log(.success, "Ask Codex request queued for this chat/tool bridge.")
            if let queue = result.json?["queue_path"] as? String {
                log(.info, "Queue: \(queue)")
            }
        } else {
            log(.error, result.error ?? "Ask Codex queue failed.")
        }
    }

    func openPythonFile() {
        let panel = NSOpenPanel()
        panel.allowedContentTypes = [.pythonScript, .plainText]
        panel.allowsMultipleSelection = false
        panel.canChooseDirectories = false
        if panel.runModal() == .OK, let url = panel.url {
            do {
                sourceCode = try String(contentsOf: url, encoding: .utf8)
                currentPythonPath = url.path
                currentProjectURL = nil
                selectedPage = .code
                log(.success, "Loaded \(url.path)")
            } catch {
                log(.error, "Could not open Python file: \(error.localizedDescription)")
            }
        }
    }

    func openSB3File() {
        let panel = NSOpenPanel()
        panel.allowedContentTypes = [UTType(filenameExtension: "sb3") ?? .data]
        panel.allowsMultipleSelection = false
        panel.canChooseDirectories = false
        if panel.runModal() == .OK, let url = panel.url {
            currentSB3Path = url.path
            adoptProjectFile(from: url, preferredName: url.deletingPathExtension().lastPathComponent)
            inspectCurrentProject()
            loadCurrentProjectInTurboWarpEditor()
            previewToken = UUID()
            selectedPage = .preview
            log(.success, "Loaded SB3 \(url.path)")
        }
    }

    func savePythonFile() {
        let panel = NSSavePanel()
        panel.allowedContentTypes = [.pythonScript, .plainText]
        panel.nameFieldStringValue = "scratch_project.py"
        if panel.runModal() == .OK, let url = panel.url {
            do {
                try sourceCode.write(to: url, atomically: true, encoding: .utf8)
                currentPythonPath = url.path
                log(.success, "Saved \(url.path)")
            } catch {
                log(.error, "Could not save Python file: \(error.localizedDescription)")
            }
        }
    }

    func saveSB3As() {
        guard let currentSB3Path else {
            log(.warning, "No SB3 to save.")
            return
        }
        let panel = NSSavePanel()
        panel.allowedContentTypes = [UTType(filenameExtension: "sb3") ?? .data]
        panel.nameFieldStringValue = "scratch_project.sb3"
        if panel.runModal() == .OK, let url = panel.url {
            do {
                if FileManager.default.fileExists(atPath: url.path) {
                    try FileManager.default.removeItem(at: url)
                }
                try FileManager.default.copyItem(at: URL(fileURLWithPath: currentSB3Path), to: url)
                log(.success, "Saved SB3 \(url.path)")
            } catch {
                log(.error, "Could not save SB3: \(error.localizedDescription)")
            }
        }
    }

    func loadSample(_ sample: SampleProject) {
        sourceCode = sample.code
        currentPythonPath = nil
        currentProjectURL = nil
        selectedPage = .code
        log(.info, "Loaded sample: \(sample.name)")
    }

    func runBusy(_ label: String, operation: @escaping () throws -> Void) {
        isBusy = true
        status = label
        Task.detached {
            do {
                try operation()
                await MainActor.run {
                    self.status = "Ready"
                    self.isBusy = false
                }
            } catch {
                await MainActor.run {
                    self.log(.error, error.localizedDescription)
                    self.status = "Ready"
                    self.isBusy = false
                }
            }
        }
    }

    @discardableResult
    func runTool(_ arguments: [String]) -> ToolResult {
        let process = Process()
        process.executableURL = URL(fileURLWithPath: "/usr/bin/env")
        process.arguments = ["python3", paths.tool.path] + arguments
        process.currentDirectoryURL = paths.engineRoot

        let stdout = Pipe()
        let stderr = Pipe()
        process.standardOutput = stdout
        process.standardError = stderr

        do {
            try process.run()
            process.waitUntilExit()
        } catch {
            return ToolResult(success: false, error: "Could not run tool: \(error.localizedDescription)")
        }

        let outputData = stdout.fileHandleForReading.readDataToEndOfFile()
        let errorData = stderr.fileHandleForReading.readDataToEndOfFile()
        let stderrText = String(data: errorData, encoding: .utf8)?.trimmingCharacters(in: .whitespacesAndNewlines)
        let json = (try? JSONSerialization.jsonObject(with: outputData)) as? [String: Any]
        let success = (json?["success"] as? Bool) ?? (process.terminationStatus == 0)
        let error = json?["error"] as? String ?? stderrText
        return ToolResult(success: success, error: error, json: json, rawData: outputData)
    }

    func loadMostRecentProjectIfAvailable() {
        guard let recentProject = projectFiles().first else { return }
        if loadProjectInTurboWarpEditor(recentProject) {
            log(.success, "Reopened latest project: \(recentProject.lastPathComponent)")
        }
    }

    func projectFiles() -> [URL] {
        do {
            try paths.fileManager.createDirectory(at: paths.projectsRoot, withIntermediateDirectories: true)
            let files = try paths.fileManager.contentsOfDirectory(
                at: paths.projectsRoot,
                includingPropertiesForKeys: [.contentModificationDateKey],
                options: [.skipsHiddenFiles]
            )
            return files
                .filter { $0.pathExtension.lowercased() == "sb3" }
                .sorted { modifiedDate($0) > modifiedDate($1) }
        } catch {
            log(.error, "Could not list projects: \(error.localizedDescription)")
            return []
        }
    }

    func projectListPayload() -> [[String: Any]] {
        projectFiles().map { project in
            [
                "name": project.deletingPathExtension().lastPathComponent,
                "filename": project.lastPathComponent,
                "path": project.path,
                "modified": modifiedDate(project).timeIntervalSince1970,
                "current": currentProjectURL?.standardizedFileURL.path == project.standardizedFileURL.path
            ]
        }
    }

    func modifiedDate(_ url: URL) -> Date {
        let values = try? url.resourceValues(forKeys: [.contentModificationDateKey])
        return values?.contentModificationDate ?? .distantPast
    }

    func projectURLFromPayload(_ payload: [String: Any]) -> URL? {
        let requestedPath = payload["path"] as? String
        let requestedName = payload["name"] as? String
        let candidates = projectFiles()
        if let requestedPath {
            let url = URL(fileURLWithPath: requestedPath).standardizedFileURL
            return candidates.first { $0.standardizedFileURL.path == url.path }
        }
        if let requestedName {
            return candidates.first {
                $0.lastPathComponent == requestedName ||
                $0.deletingPathExtension().lastPathComponent == requestedName
            }
        }
        return nil
    }

    @discardableResult
    func adoptProjectFile(from sourceURL: URL, preferredName: String) -> URL? {
        let destination = projectURLForAdopting(named: preferredName)
        do {
            try paths.fileManager.createDirectory(at: paths.projectsRoot, withIntermediateDirectories: true)
            if sourceURL.standardizedFileURL.path == destination.standardizedFileURL.path {
                currentProjectURL = destination
                currentSB3Path = destination.path
                return destination
            }
            if paths.fileManager.fileExists(atPath: destination.path) {
                try paths.fileManager.removeItem(at: destination)
            }
            try paths.fileManager.copyItem(at: sourceURL, to: destination)
            currentProjectURL = destination
            currentSB3Path = destination.path
            return destination
        } catch {
            log(.error, "Could not add project to ScratchCodex folder: \(error.localizedDescription)")
            return nil
        }
    }

    func projectURLForAdopting(named rawName: String) -> URL {
        if let currentProjectURL {
            return currentProjectURL
        }
        let cleanName = sanitizedProjectName(rawName)
        return paths.projectsRoot.appendingPathComponent(cleanName).appendingPathExtension("sb3")
    }

    func saveAutosavedProject(base64: String, title: String?) throws -> URL {
        guard let data = Data(base64Encoded: base64) else {
            throw ScratchCodexError.tool("Editor sent invalid SB3 data.")
        }
        let destination = currentProjectURL ?? uniqueProjectURL(named: title ?? "Untitled Project")
        try paths.fileManager.createDirectory(at: paths.projectsRoot, withIntermediateDirectories: true)
        try data.write(to: destination, options: .atomic)
        currentProjectURL = destination
        currentSB3Path = destination.path
        return destination
    }

    func uniqueProjectURL(named rawName: String) -> URL {
        let cleanName = sanitizedProjectName(rawName)
        let base = paths.projectsRoot.appendingPathComponent(cleanName).appendingPathExtension("sb3")
        if currentProjectURL?.standardizedFileURL.path == base.standardizedFileURL.path {
            return base
        }
        if !paths.fileManager.fileExists(atPath: base.path) {
            return base
        }
        var index = 2
        while true {
            let candidate = paths.projectsRoot
                .appendingPathComponent("\(cleanName) \(index)")
                .appendingPathExtension("sb3")
            if !paths.fileManager.fileExists(atPath: candidate.path) {
                return candidate
            }
            index += 1
        }
    }

    func sanitizedProjectName(_ rawName: String) -> String {
        let trimmed = rawName.trimmingCharacters(in: .whitespacesAndNewlines)
        let fallback = trimmed.isEmpty ? "Untitled Project" : trimmed
        let invalid = CharacterSet(charactersIn: "/\\:?%*|\"<>")
        let components = fallback.components(separatedBy: invalid)
        let name = components.joined(separator: "-").trimmingCharacters(in: .whitespacesAndNewlines)
        return name.isEmpty ? "Untitled Project" : String(name.prefix(80))
    }

    func handleNativeEditorCommand(action: String, payload: [String: Any], completion: @escaping ([String: Any]) -> Void) {
        switch action {
        case "list_projects":
            completion([
                "success": true,
                "projects_root": paths.projectsRoot.path,
                "projects": projectListPayload()
            ])
        case "load_project":
            guard let projectURL = projectURLFromPayload(payload) else {
                completion(["success": false, "error": "Project not found"])
                return
            }
            let loaded = loadProjectInTurboWarpEditor(projectURL)
            completion([
                "success": loaded,
                "project": [
                    "name": projectURL.deletingPathExtension().lastPathComponent,
                    "filename": projectURL.lastPathComponent,
                    "path": projectURL.path
                ],
                "editor_url": editorURL.absoluteString
            ])
        case "autosave_project":
            guard let base64 = payload["base64"] as? String else {
                completion(["success": false, "error": "No SB3 data"])
                return
            }
            do {
                let url = try saveAutosavedProject(base64: base64, title: payload["title"] as? String)
                completion([
                    "success": true,
                    "project": [
                        "name": url.deletingPathExtension().lastPathComponent,
                        "filename": url.lastPathComponent,
                        "path": url.path,
                        "modified": modifiedDate(url).timeIntervalSince1970
                    ],
                    "projects": projectListPayload()
                ])
            } catch {
                completion(["success": false, "error": error.localizedDescription])
            }
        default:
            completion(["success": false, "error": "Unknown native command"])
        }
    }

    func startAppCommandBridge() {
        _ = paths.ensureWorkspace()
        guard !isCommandPolling else { return }
        markExistingAppCommandsProcessed()
        isCommandPolling = true
        scheduleAppCommandPoll()
    }

    func markExistingAppCommandsProcessed() {
        let commandFile = paths.workspace.appendingPathComponent("app_commands.jsonl")
        guard let text = try? String(contentsOf: commandFile, encoding: .utf8) else { return }
        for line in text.split(separator: "\n") {
            guard let data = String(line).data(using: .utf8),
                  let command = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
                  let id = command["id"] as? String else {
                continue
            }
            processedCommandIDs.insert(id)
        }
    }

    func scheduleAppCommandPoll() {
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.35) { [weak self] in
            guard let self, self.isCommandPolling else { return }
            self.pollAppCommands()
            self.scheduleAppCommandPoll()
        }
    }

    func pollAppCommands() {
        let commandFile = paths.workspace.appendingPathComponent("app_commands.jsonl")
        guard let text = try? String(contentsOf: commandFile, encoding: .utf8) else { return }
        for line in text.split(separator: "\n") {
            guard let data = String(line).data(using: .utf8),
                  let command = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
                  let id = command["id"] as? String,
                  !processedCommandIDs.contains(id),
                  let action = command["action"] as? String,
                  let resultPath = command["result_path"] as? String else {
                continue
            }
            let payload = command["payload"] as? [String: Any] ?? [:]
            processedCommandIDs.insert(id)
            handleAppCommand(id: id, action: action, payload: payload, resultPath: resultPath)
        }
    }

    func handleAppCommand(id: String, action: String, payload: [String: Any], resultPath: String) {
        bridgeStatus = "Running \(action)"
        switch action {
        case "list_projects":
            writeCommandResult([
                "success": true,
                "id": id,
                "action": action,
                "projects_root": paths.projectsRoot.path,
                "projects": projectListPayload()
            ], to: resultPath)
            bridgeStatus = "Projects listed"
        case "load_project":
            guard let projectURL = projectURLFromPayload(payload) else {
                writeCommandResult(["success": false, "id": id, "action": action, "error": "Project not found"], to: resultPath)
                bridgeStatus = "Load project failed"
                return
            }
            let loaded = loadProjectInTurboWarpEditor(projectURL)
            writeCommandResult([
                "success": loaded,
                "id": id,
                "action": action,
                "project": [
                    "name": projectURL.deletingPathExtension().lastPathComponent,
                    "filename": projectURL.lastPathComponent,
                    "path": projectURL.path
                ],
                "editor_url": editorURL.absoluteString
            ], to: resultPath)
            bridgeStatus = loaded ? "Project loaded" : "Load project failed"
        case "set_source":
            let sourceFromPayload = payload["source"] as? String
            let sourceFromPath: String? = {
                guard let path = payload["path"] as? String else { return nil }
                return try? String(contentsOf: URL(fileURLWithPath: path), encoding: .utf8)
            }()
            guard let source = sourceFromPayload ?? sourceFromPath else {
                writeCommandResult(["success": false, "id": id, "action": action, "error": "No source or readable path provided"], to: resultPath)
                bridgeStatus = "Set source failed"
                return
            }
            sourceCode = source
            currentPythonPath = payload["path"] as? String
            currentProjectURL = nil
            selectedPage = .code
            writeCommandResult([
                "success": true,
                "id": id,
                "action": action,
                "path": currentPythonPath as Any,
                "characters": source.count
            ], to: resultPath)
            bridgeStatus = "Source loaded"
        case "compile_current":
            do {
                let output = try compileCurrentSynchronously()
                writeCommandResult(["success": true, "id": id, "action": action, "output_path": output], to: resultPath)
                bridgeStatus = "Compiled"
            } catch {
                writeCommandResult(["success": false, "id": id, "action": action, "error": error.localizedDescription], to: resultPath)
                bridgeStatus = "Compile failed"
            }
        case "inspect_current":
            inspectCurrentProject()
            writeCommandResult([
                "success": true,
                "id": id,
                "action": action,
                "sb3_path": currentSB3Path as Any,
                "target_count": projectSummary?.targetCount as Any,
                "block_count": projectSummary?.blockCount as Any
            ], to: resultPath)
            bridgeStatus = "Inspected"
        case "load_generated":
            loadCurrentProjectInTurboWarpEditor()
            writeCommandResult(["success": true, "id": id, "action": action, "editor_url": editorURL.absoluteString], to: resultPath)
            bridgeStatus = "Loaded generated project"
        case "decompile_current":
            guard let currentSB3Path else {
                writeCommandResult(["success": false, "id": id, "action": action, "error": "No current SB3"], to: resultPath)
                return
            }
            let outputURL = paths.workspace.appendingPathComponent("decompiled_project.py")
            let result = runTool(["decompile", "--input", currentSB3Path, "--output", outputURL.path])
            if result.success {
                writeCommandResult(["success": true, "id": id, "action": action, "output_path": outputURL.path], to: resultPath)
                bridgeStatus = "Decompiled"
            } else {
                writeCommandResult(["success": false, "id": id, "action": action, "error": result.error ?? "Decompile failed"], to: resultPath)
                bridgeStatus = "Decompile failed"
            }
        case "roundtrip_current":
            let sourceURL = paths.workspace.appendingPathComponent("current_project.py")
            do {
                try sourceCode.write(to: sourceURL, atomically: true, encoding: .utf8)
                let process = Process()
                process.executableURL = URL(fileURLWithPath: "/usr/bin/env")
                process.arguments = ["bash", paths.engineRoot.appendingPathComponent("tools/roundtrip_test.sh").path, sourceURL.path, "--json"]
                process.currentDirectoryURL = paths.engineRoot
                let pipe = Pipe()
                process.standardOutput = pipe
                process.standardError = pipe
                try process.run()
                process.waitUntilExit()
                let data = pipe.fileHandleForReading.readDataToEndOfFile()
                var payload: [String: Any] = ["success": process.terminationStatus == 0, "id": id, "action": action]
                if let decoded = try? JSONSerialization.jsonObject(with: data) as? [String: Any] {
                    payload.merge(decoded) { _, new in new }
                } else {
                    payload["output"] = String(data: data, encoding: .utf8) ?? ""
                }
                writeCommandResult(payload, to: resultPath)
                bridgeStatus = "Roundtrip checked"
            } catch {
                writeCommandResult(["success": false, "id": id, "action": action, "error": error.localizedDescription], to: resultPath)
            }
        case "export_context":
            var payload: [String: Any] = [
                "success": true,
                "id": id,
                "action": action,
                "python_path": currentPythonPath as Any,
                "sb3_path": currentSB3Path as Any,
                "source_code": sourceCode,
                "bridge_status": bridgeStatus
            ]
            if let projectSummary,
               let data = try? JSONEncoder().encode(projectSummary),
               let json = try? JSONSerialization.jsonObject(with: data) {
                payload["project_summary"] = json
            }
            writeCommandResult(payload, to: resultPath)
            bridgeStatus = "Context exported"
        case _ where Self.editorActions.contains(action):
            NotificationCenter.default.post(
                name: .scratchCodexEditorCommand,
                object: nil,
                userInfo: ["id": id, "action": action, "payload": payload, "resultPath": resultPath]
            )
        default:
            writeCommandResult(["success": false, "id": id, "action": action, "error": "Unknown command"], to: resultPath)
            bridgeStatus = "Unknown command"
        }
    }

    static let editorActions: Set<String> = [
        "editor_green_flag", "editor_pause", "editor_stop", "editor_restart",
        "editor_status", "editor_snapshot", "stage_screenshot", "stage_large",
        "sprite_snapshot", "project_title", "force_autosave"
    ]

    func writeCommandResult(_ payload: [String: Any], to resultPath: String) {
        do {
            let url = URL(fileURLWithPath: resultPath)
            try FileManager.default.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
            let data = try JSONSerialization.data(withJSONObject: payload, options: [.prettyPrinted, .sortedKeys])
            try data.write(to: url, options: .atomic)
        } catch {
            log(.error, "Could not write command result: \(error.localizedDescription)")
        }
    }

    func log(_ kind: ConsoleKind, _ message: String) {
        DispatchQueue.main.async {
            self.console.append(ConsoleLine(kind: kind, message: message))
            if self.console.count > 400 {
                self.console.removeFirst(self.console.count - 400)
            }
        }
    }
}

struct AppPaths {
    let bundle = Bundle.main
    let fileManager = FileManager.default

    var resourceRoot: URL {
        bundle.resourceURL ?? URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
    }

    var engineRoot: URL {
        let bundled = resourceRoot.appendingPathComponent("Engine", isDirectory: true)
        if fileManager.fileExists(atPath: bundled.appendingPathComponent("tools/scratchcodex_tool.py").path) {
            return bundled
        }
        return projectRoot
    }

    var projectRoot: URL {
        var url = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
        for _ in 0..<5 {
            if fileManager.fileExists(atPath: url.appendingPathComponent("tools/scratchcodex_tool.py").path) {
                return url
            }
            url.deleteLastPathComponent()
        }
        return URL(fileURLWithPath: "/Users/derek/Projects/Scrath compiler")
    }

    var tool: URL {
        engineRoot.appendingPathComponent("tools/scratchcodex_tool.py")
    }

    var previewHTML: URL {
        let bundled = resourceRoot.appendingPathComponent("Web/preview.html")
        if fileManager.fileExists(atPath: bundled.path) {
            return bundled
        }
        return projectRoot.appendingPathComponent("Resources/Web/preview.html")
    }

    var turboWarpRoot: URL {
        let bundled = resourceRoot.appendingPathComponent("TurboWarp", isDirectory: true)
        if fileManager.fileExists(atPath: bundled.appendingPathComponent("editor.html").path) {
            return bundled
        }
        return projectRoot.appendingPathComponent("vendor/turbowarp-scratch-gui/build", isDirectory: true)
    }

    var editorHTML: URL {
        let bundled = turboWarpRoot.appendingPathComponent("editor.html")
        if fileManager.fileExists(atPath: bundled.path) {
            return bundled
        }
        let localBuild = projectRoot.appendingPathComponent("vendor/turbowarp-scratch-gui/build/editor.html")
        if fileManager.fileExists(atPath: localBuild.path) {
            return localBuild
        }
        return URL(string: "https://turbowarp.org/editor")!
    }

    var codexBridgeJS: URL {
        let bundled = resourceRoot.appendingPathComponent("Web/codex-bridge.js")
        if fileManager.fileExists(atPath: bundled.path) {
            return bundled
        }
        return projectRoot.appendingPathComponent("Resources/Web/codex-bridge.js")
    }

    var workspace: URL {
        let appSupport = fileManager.urls(for: .applicationSupportDirectory, in: .userDomainMask).first!
        return appSupport.appendingPathComponent("ScratchCodex", isDirectory: true)
    }

    var editorServerRoot: URL {
        workspace.appendingPathComponent("EditorServerRoot", isDirectory: true)
    }

    var projectsRoot: URL {
        workspace.appendingPathComponent("Projects", isDirectory: true)
    }

    func ensureWorkspace() -> Bool {
        do {
            try fileManager.createDirectory(at: workspace, withIntermediateDirectories: true)
            try fileManager.createDirectory(at: projectsRoot, withIntermediateDirectories: true)
            return true
        } catch {
            return false
        }
    }
}

extension URL {
    func withQueryItem(name: String, value: String) -> URL? {
        if isFileURL {
            var components = URLComponents()
            components.scheme = "file"
            components.path = path
            components.percentEncodedQueryItems = [URLQueryItem(name: name, value: value)]
            return components.url
        }
        guard var components = URLComponents(url: self, resolvingAgainstBaseURL: false) else {
            return nil
        }
        var queryItems = components.queryItems ?? []
        queryItems.removeAll { $0.name == name }
        queryItems.append(URLQueryItem(name: name, value: value))
        components.queryItems = queryItems
        return components.url
    }
}

struct ContentView: View {
    @EnvironmentObject private var model: ScratchCodexModel

    var body: some View {
        TurboWarpEditorWebView(
            editorURL: model.editorURL,
            bridgeScriptURL: model.paths.codexBridgeJS,
            onNativeCommand: { action, payload, completion in
                model.handleNativeEditorCommand(action: action, payload: payload, completion: completion)
            },
            onStatus: { status in
                model.bridgeStatus = status
                model.log(.info, "Editor bridge: \(status)")
            }
        )
        .ignoresSafeArea()
        .background(.black)
    }
}

struct TurboWarpEditorWebView: NSViewRepresentable {
    let editorURL: URL
    let bridgeScriptURL: URL
    let onNativeCommand: (String, [String: Any], @escaping ([String: Any]) -> Void) -> Void
    let onStatus: (String) -> Void
    private static let macOSKeyBeepGuardScript = """
    (function() {
      if (window.__scratchCodexKeyBeepGuardInstalled) return;
      window.__scratchCodexKeyBeepGuardInstalled = true;

      const isEditableTarget = target => {
        if (!target) return false;
        const element = target.nodeType === 1 ? target : target.parentElement;
        if (!element || !element.closest) return false;
        return Boolean(element.closest(
          'input, textarea, select, [contenteditable]:not([contenteditable="false"])'
        ));
      };

      const preventMacBeep = event => {
        if (event.defaultPrevented || event.isComposing) return;
        if (event.metaKey || event.ctrlKey || event.altKey) return;
        if (isEditableTarget(event.target)) return;
        event.preventDefault();
      };

      window.addEventListener('keydown', preventMacBeep, true);
      window.addEventListener('keypress', preventMacBeep, true);
    })();
    """

    func makeNSView(context: Context) -> WKWebView {
        let configuration = WKWebViewConfiguration()
        configuration.preferences.javaScriptCanOpenWindowsAutomatically = true
        let keyBeepGuardScript = WKUserScript(
            source: Self.macOSKeyBeepGuardScript,
            injectionTime: .atDocumentStart,
            forMainFrameOnly: true
        )
        configuration.userContentController.addUserScript(keyBeepGuardScript)
        if let scriptSource = try? String(contentsOf: bridgeScriptURL, encoding: .utf8) {
            let userScript = WKUserScript(source: scriptSource, injectionTime: .atDocumentEnd, forMainFrameOnly: true)
            configuration.userContentController.addUserScript(userScript)
        }
        configuration.userContentController.add(context.coordinator, name: "codexBridge")
        let webView = WKWebView(frame: .zero, configuration: configuration)
        context.coordinator.webView = webView
        webView.navigationDelegate = context.coordinator
        webView.allowsMagnification = true
        webView.customUserAgent = "ScratchCodex/0.1 TurboWarpEmbedded"
        load(editorURL, in: webView, coordinator: context.coordinator)
        return webView
    }

    func updateNSView(_ webView: WKWebView, context: Context) {
        context.coordinator.onStatus = onStatus
        context.coordinator.onNativeCommand = onNativeCommand
        context.coordinator.bridgeScriptURL = bridgeScriptURL
        if context.coordinator.requestedEditorURL != editorURL.absoluteString {
            load(editorURL, in: webView, coordinator: context.coordinator)
        }
    }

    func makeCoordinator() -> Coordinator {
        Coordinator(onStatus: onStatus, onNativeCommand: onNativeCommand, bridgeScriptURL: bridgeScriptURL)
    }

    private func load(_ url: URL, in webView: WKWebView, coordinator: Coordinator) {
        coordinator.requestedEditorURL = url.absoluteString
        if url.isFileURL {
            webView.loadFileURL(url, allowingReadAccessTo: url.deletingLastPathComponent())
        } else {
            webView.load(URLRequest(url: url))
        }
    }

    final class Coordinator: NSObject, WKNavigationDelegate, WKScriptMessageHandler {
        weak var webView: WKWebView?
        var onStatus: (String) -> Void
        var onNativeCommand: (String, [String: Any], @escaping ([String: Any]) -> Void) -> Void
        var bridgeScriptURL: URL
        var requestedEditorURL: String?

        init(
            onStatus: @escaping (String) -> Void,
            onNativeCommand: @escaping (String, [String: Any], @escaping ([String: Any]) -> Void) -> Void,
            bridgeScriptURL: URL
        ) {
            self.onStatus = onStatus
            self.onNativeCommand = onNativeCommand
            self.bridgeScriptURL = bridgeScriptURL
            super.init()
            NotificationCenter.default.addObserver(
                self,
                selector: #selector(handleEditorCommand(_:)),
                name: .scratchCodexEditorCommand,
                object: nil
            )
        }

        deinit {
            NotificationCenter.default.removeObserver(self)
        }

        func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
            reinjectBridgeIfNeeded(into: webView)
            webView.window?.makeFirstResponder(webView)
            onStatus("Codex tools injected")
        }

        func userContentController(_ userContentController: WKUserContentController, didReceive message: WKScriptMessage) {
            guard let dict = message.body as? [String: Any] else { return }
            if let text = dict["text"] as? String {
                onStatus(text)
            }
            if dict["type"] as? String == "nativeCommand",
               let id = dict["id"] as? String,
               let action = dict["action"] as? String {
                let payload = dict["payload"] as? [String: Any] ?? [:]
                onNativeCommand(action, payload) { result in
                    DispatchQueue.main.async {
                        self.resolveNativeCommand(id: id, payload: result)
                    }
                }
            }
        }

        func resolveNativeCommand(id: String, payload: [String: Any]) {
            guard let webView else { return }
            let idJSON = (try? String(data: JSONEncoder().encode(id), encoding: .utf8)) ?? "\"\""
            let payloadJSON = (try? String(
                data: JSONSerialization.data(withJSONObject: payload, options: []),
                encoding: .utf8
            )) ?? "{\"success\":false,\"error\":\"Could not serialize native response\"}"
            let script = "window.__scratchCodexNativeResolve && window.__scratchCodexNativeResolve(\(idJSON), \(payloadJSON));"
            webView.evaluateJavaScript(script)
        }

        func reinjectBridgeIfNeeded(into webView: WKWebView) {
            guard let source = try? String(contentsOf: bridgeScriptURL, encoding: .utf8) else { return }
            webView.evaluateJavaScript("Boolean(window.__scratchCodexInstalled)") { result, _ in
                if (result as? Bool) != true {
                    webView.evaluateJavaScript(source)
                }
            }
        }

        @objc func handleEditorCommand(_ notification: Notification) {
            guard let webView,
                  let userInfo = notification.userInfo,
                  let id = userInfo["id"] as? String,
                  let action = userInfo["action"] as? String,
                  let resultPath = userInfo["resultPath"] as? String else {
                return
            }
            let payload = userInfo["payload"] as? [String: Any] ?? [:]
            guard editorIsCurrent(for: action, webView: webView, payload: payload) else {
                writeResult([
                    "success": false,
                    "id": id,
                    "action": action,
                    "error": "Editor has not loaded the requested project yet. Run load_generated, then retry after editor_status shows the expected URL.",
                    "current_url": webView.url?.absoluteString as Any,
                    "expected_url": requestedEditorURL as Any,
                    "hint": "This prevents stale stage screenshots and green-flag runs from being mistaken for the newest SB3."
                ], resultPath: resultPath)
                return
            }
            let payloadJSON = (try? String(
                data: JSONSerialization.data(withJSONObject: payload, options: []),
                encoding: .utf8
            )) ?? "{}"
            let actionJSON = (try? String(
                data: JSONEncoder().encode(action),
                encoding: .utf8
            )) ?? "\"\(action.replacingOccurrences(of: "\"", with: "\\\""))\""
            let script = """
            (function() {
              try {
                if (!window.__scratchCodexBridgeExecute) {
                  return JSON.stringify({success:false,error:'ScratchCodex bridge is not installed'});
                }
                var callbackId = 'swift-' + Date.now() + '-' + Math.random().toString(36).slice(2);
                window.__scratchCodexAsyncResults = window.__scratchCodexAsyncResults || {};
                Promise.resolve(window.__scratchCodexBridgeExecute(\(actionJSON), \(payloadJSON)))
                  .then(function(result) {
                    window.__scratchCodexAsyncResults[callbackId] = result || {success:false,error:'No result'};
                  })
                  .catch(function(error) {
                    window.__scratchCodexAsyncResults[callbackId] = {success:false,error:String(error)};
                  });
                return JSON.stringify({success:true,async_callback_id:callbackId});
               } catch (error) {
                return JSON.stringify({success:false,error:String(error)});
              }
            })();
            """
            webView.evaluateJavaScript(script) { value, error in
                if let error {
                    self.writeResult(["success": false, "id": id, "action": action, "error": error.localizedDescription], resultPath: resultPath)
                    return
                }
                let resultString = value as? String ?? "{}"
                var payload: [String: Any] = ["success": true, "id": id, "action": action]
                if let data = resultString.data(using: .utf8),
                   let decoded = try? JSONSerialization.jsonObject(with: data) as? [String: Any] {
                    payload.merge(decoded) { _, new in new }
                }
                if let callbackID = payload["async_callback_id"] as? String {
                    self.collectAsyncEditorResult(
                        callbackID: callbackID,
                        id: id,
                        action: action,
                        resultPath: resultPath,
                        attempt: 0
                    )
                } else {
                    self.finishEditorCommand(payload, action: action, resultPath: resultPath)
                }
            }
        }

        func collectAsyncEditorResult(callbackID: String, id: String, action: String, resultPath: String, attempt: Int) {
            guard let webView else { return }
            if attempt > 80 {
                writeResult([
                    "success": false,
                    "id": id,
                    "action": action,
                    "error": "Timed out waiting for async editor result"
                ], resultPath: resultPath)
                return
            }
            let callbackJSON = (try? String(data: JSONEncoder().encode(callbackID), encoding: .utf8)) ?? "\"\""
            let script = """
            (function() {
              var id = \(callbackJSON);
              var store = window.__scratchCodexAsyncResults || {};
              if (!Object.prototype.hasOwnProperty.call(store, id)) return null;
              var result = store[id];
              delete store[id];
              return JSON.stringify(result || {success:false,error:'No result'});
            })();
            """
            webView.evaluateJavaScript(script) { value, error in
                if let error {
                    self.writeResult(["success": false, "id": id, "action": action, "error": error.localizedDescription], resultPath: resultPath)
                    return
                }
                guard let resultString = value as? String, !resultString.isEmpty else {
                    DispatchQueue.main.asyncAfter(deadline: .now() + 0.1) {
                        self.collectAsyncEditorResult(
                            callbackID: callbackID,
                            id: id,
                            action: action,
                            resultPath: resultPath,
                            attempt: attempt + 1
                        )
                    }
                    return
                }
                var payload: [String: Any] = ["success": true, "id": id, "action": action]
                if let data = resultString.data(using: .utf8),
                   let decoded = try? JSONSerialization.jsonObject(with: data) as? [String: Any] {
                    payload.merge(decoded) { _, new in new }
                }
                self.finishEditorCommand(payload, action: action, resultPath: resultPath)
            }
        }

        func finishEditorCommand(_ payload: [String: Any], action: String, resultPath: String) {
            var payload = payload
            if let dataURL = payload["data_url"] as? String,
               let screenshotPath = writeScreenshot(dataURL: dataURL, action: action) {
                payload["screenshot_path"] = screenshotPath
                payload.removeValue(forKey: "data_url")
            }
            writeResult(payload, resultPath: resultPath)
        }

        func editorIsCurrent(for action: String, webView: WKWebView, payload: [String: Any]) -> Bool {
            if (payload["allow_stale_editor"] as? Bool) == true {
                return true
            }
            let guardedActions: Set<String> = [
                "editor_green_flag",
                "editor_restart",
                "editor_snapshot",
                "stage_screenshot",
                "sprite_snapshot",
                "project_title",
                "force_autosave"
            ]
            guard guardedActions.contains(action),
                  let expected = requestedEditorURL,
                  expected.contains("project_url=") else {
                return true
            }
            guard let current = webView.url?.absoluteString else {
                return false
            }
            if current == expected {
                return true
            }
            return projectURLValue(from: current) == projectURLValue(from: expected)
        }

        func projectURLValue(from rawURL: String) -> String? {
            guard let url = URL(string: rawURL),
                  let components = URLComponents(url: url, resolvingAgainstBaseURL: false) else {
                return nil
            }
            return components.queryItems?.first { $0.name == "project_url" }?.value
        }

        func writeScreenshot(dataURL: String, action: String) -> String? {
            guard let comma = dataURL.firstIndex(of: ",") else { return nil }
            let encoded = String(dataURL[dataURL.index(after: comma)...])
            guard let data = Data(base64Encoded: encoded) else { return nil }
            let folder = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask).first!
                .appendingPathComponent("ScratchCodex/screenshots", isDirectory: true)
            do {
                try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
                let url = folder.appendingPathComponent("\(action)-\(Int(Date().timeIntervalSince1970)).png")
                try data.write(to: url, options: .atomic)
                return url.path
            } catch {
                return nil
            }
        }

        func writeResult(_ payload: [String: Any], resultPath: String) {
            do {
                let url = URL(fileURLWithPath: resultPath)
                try FileManager.default.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
                let data = try JSONSerialization.data(withJSONObject: payload, options: [.prettyPrinted, .sortedKeys])
                try data.write(to: url, options: .atomic)
            } catch {
                onStatus("Could not write command result: \(error.localizedDescription)")
            }
        }
    }
}

struct CodexOverlayDrawer: View {
    @EnvironmentObject private var model: ScratchCodexModel
    @Binding var isVisible: Bool

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack {
                Label("Codex", systemImage: "sparkles")
                    .font(.system(size: 18, weight: .bold))
                Spacer()
                Button { isVisible = false } label: {
                    Image(systemName: "xmark")
                }
                .buttonStyle(.plain)
            }

            Text("Ask Codex about this Scratch project, compile the Python DSL, or inspect the generated SB3 from this chat.")
                .font(.caption)
                .foregroundStyle(.secondary)
                .fixedSize(horizontal: false, vertical: true)

            TextEditor(text: $model.askPrompt)
                .font(.system(size: 14))
                .frame(height: 130)
                .padding(8)
                .scrollContentBackground(.hidden)
                .background(Color.black.opacity(0.32), in: RoundedRectangle(cornerRadius: 8))

            HStack {
                Button { model.sendAskCodex() } label: {
                    Label("Queue", systemImage: "paperplane.fill")
                }
                .buttonStyle(.borderedProminent)

                Button { model.compileAndPreview() } label: {
                    Label("Compile", systemImage: "hammer.fill")
                }
                .disabled(model.isBusy)

                Button { model.inspectCurrentProject() } label: {
                    Label("Inspect", systemImage: "list.bullet.rectangle")
                }
                .disabled(model.currentSB3Path == nil)
            }

            Divider()

            if let summary = model.projectSummary {
                HStack {
                    OverlayMetric(title: "Targets", value: "\(summary.targetCount)")
                    OverlayMetric(title: "Blocks", value: "\(summary.blockCount)")
                }
                ScrollView {
                    VStack(alignment: .leading, spacing: 8) {
                        ForEach(summary.targets) { target in
                            VStack(alignment: .leading, spacing: 4) {
                                HStack {
                                    Image(systemName: target.isStage ? "rectangle" : "person.crop.square")
                                    Text(target.name ?? "Unnamed")
                                        .font(.system(size: 12, weight: .bold))
                                    Spacer()
                                    Text("\(target.blocks)")
                                        .font(.caption2)
                                        .foregroundStyle(.secondary)
                                }
                                if !target.variables.isEmpty {
                                    Text(target.variables.joined(separator: ", "))
                                        .font(.caption2)
                                        .foregroundStyle(.secondary)
                                        .lineLimit(2)
                                }
                            }
                            .padding(8)
                            .background(Color.white.opacity(0.06), in: RoundedRectangle(cornerRadius: 7))
                        }
                    }
                }
                .frame(maxHeight: 180)
            } else {
                Text("No generated SB3 inspected yet.")
                    .font(.caption)
                    .foregroundStyle(.secondary)
            }

            if let sb3 = model.currentSB3Path {
                Text(sb3)
                    .font(.caption2.monospaced())
                    .foregroundStyle(.secondary)
                    .lineLimit(3)
                    .textSelection(.enabled)
            }
        }
        .padding(14)
        .background(.regularMaterial, in: RoundedRectangle(cornerRadius: 14))
        .shadow(radius: 18, y: 8)
    }
}

struct OverlayMetric: View {
    let title: String
    let value: String

    var body: some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(value)
                .font(.system(size: 20, weight: .bold))
            Text(title)
                .font(.caption2)
                .foregroundStyle(.secondary)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(9)
        .background(Color.white.opacity(0.07), in: RoundedRectangle(cornerRadius: 8))
    }
}

struct ConsoleOverlay: View {
    @EnvironmentObject private var model: ScratchCodexModel

    var body: some View {
        VStack(spacing: 0) {
            HStack {
                Label("Codex Bridge", systemImage: "terminal")
                    .font(.system(size: 12, weight: .bold))
                Spacer()
                Text(model.status)
                    .font(.caption2)
                    .foregroundStyle(.secondary)
                Button("Clear") { model.console.removeAll() }
                    .font(.caption2)
            }
            .padding(.horizontal, 10)
            .padding(.vertical, 5)

            ScrollViewReader { proxy in
                ScrollView {
                    LazyVStack(alignment: .leading, spacing: 2) {
                        ForEach(model.console.suffix(12)) { line in
                            Text(line.message)
                                .font(.system(size: 11, design: .monospaced))
                                .foregroundStyle(line.kind.color)
                                .frame(maxWidth: .infinity, alignment: .leading)
                                .id(line.id)
                        }
                    }
                    .padding(.horizontal, 10)
                    .padding(.bottom, 8)
                }
                .onChange(of: model.console.count) { _ in
                    if let last = model.console.last { proxy.scrollTo(last.id, anchor: .bottom) }
                }
            }
        }
        .background(.regularMaterial, in: RoundedRectangle(cornerRadius: 12))
        .shadow(radius: 14, y: 6)
    }
}

struct ScratchPreviewWebView: NSViewRepresentable {
    let previewHTML: URL
    let sb3URL: URL?
    let reloadToken: UUID
    let onStatus: (String) -> Void

    func makeCoordinator() -> Coordinator {
        Coordinator(onStatus: onStatus)
    }

    func makeNSView(context: Context) -> WKWebView {
        let config = WKWebViewConfiguration()
        config.userContentController.add(context.coordinator, name: "previewStatus")
        let webView = WKWebView(frame: .zero, configuration: config)
        webView.navigationDelegate = context.coordinator
        webView.setValue(false, forKey: "drawsBackground")
        webView.loadFileURL(previewHTML, allowingReadAccessTo: previewHTML.deletingLastPathComponent())
        context.coordinator.pendingSB3URL = sb3URL
        return webView
    }

    func updateNSView(_ webView: WKWebView, context: Context) {
        context.coordinator.pendingSB3URL = sb3URL
        context.coordinator.reloadToken = reloadToken
        if webView.url == nil {
            webView.loadFileURL(previewHTML, allowingReadAccessTo: previewHTML.deletingLastPathComponent())
        } else {
            context.coordinator.loadProjectIfPossible(in: webView)
        }
    }

    final class Coordinator: NSObject, WKNavigationDelegate, WKScriptMessageHandler {
        let onStatus: (String) -> Void
        var pendingSB3URL: URL?
        var reloadToken: UUID?
        var loadedToken: UUID?
        var pageReady = false

        init(onStatus: @escaping (String) -> Void) {
            self.onStatus = onStatus
        }

        func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
            pageReady = true
            loadProjectIfPossible(in: webView)
        }

        func loadProjectIfPossible(in webView: WKWebView) {
            guard pageReady, let pendingSB3URL, reloadToken != loadedToken else { return }
            guard let data = try? Data(contentsOf: pendingSB3URL) else {
                onStatus("Could not read \(pendingSB3URL.path)")
                return
            }
            let encoded = data.base64EncodedString()
            let script = "window.loadSB3Base64('\(encoded)')"
            loadedToken = reloadToken
            webView.evaluateJavaScript(script) { _, error in
                if let error {
                    self.onStatus("JavaScript error: \(error.localizedDescription)")
                }
            }
        }

        func userContentController(_ userContentController: WKUserContentController, didReceive message: WKScriptMessage) {
            if let text = message.body as? String {
                onStatus(text)
            }
        }
    }
}

enum AppPage: String, CaseIterable, Identifiable {
    case code
    case preview
    case codex

    var id: String { rawValue }

    var title: String {
        switch self {
        case .code: return "Code"
        case .preview: return "Preview"
        case .codex: return "Codex"
        }
    }

    var systemImage: String {
        switch self {
        case .code: return "curlybraces"
        case .preview: return "play.rectangle"
        case .codex: return "sparkles"
        }
    }
}

struct ConsoleLine: Identifiable {
    let id = UUID()
    let kind: ConsoleKind
    let message: String
}

enum ConsoleKind {
    case info
    case success
    case warning
    case error

    var color: Color {
        switch self {
        case .info: return .secondary
        case .success: return .green
        case .warning: return .orange
        case .error: return .red
        }
    }
}

struct ToolResult {
    let success: Bool
    let error: String?
    let json: [String: Any]?
    let rawData: Data?

    init(success: Bool, error: String?, json: [String: Any]? = nil, rawData: Data? = nil) {
        self.success = success
        self.error = error
        self.json = json
        self.rawData = rawData
    }
}

enum ScratchCodexError: LocalizedError {
    case tool(String)

    var errorDescription: String? {
        switch self {
        case .tool(let message): return message
        }
    }
}

struct ProjectSummary: Codable {
    let success: Bool
    let inputPath: String?
    let targetCount: Int
    let blockCount: Int
    let targets: [ProjectTarget]
    let extensions: [String]
    let hasEmbeddedPython: Bool

    enum CodingKeys: String, CodingKey {
        case success
        case inputPath = "input_path"
        case targetCount = "target_count"
        case blockCount = "block_count"
        case targets
        case extensions
        case hasEmbeddedPython = "has_embedded_python"
    }
}

struct ProjectTarget: Codable, Identifiable {
    var id: String { name ?? UUID().uuidString }
    let name: String?
    let isStage: Bool
    let visible: Bool?
    let x: Double?
    let y: Double?
    let blocks: Int
    let variables: [String]
    let lists: [String]
    let costumes: [String]
    let sounds: [String]
    let scripts: [ScriptSummary]

    enum CodingKeys: String, CodingKey {
        case name
        case isStage = "is_stage"
        case visible
        case x
        case y
        case blocks
        case variables
        case lists
        case costumes
        case sounds
        case scripts
    }
}

struct ScriptSummary: Codable, Identifiable {
    let id: String
    let opcode: String
    let x: Double?
    let y: Double?
}

struct SampleProject: Identifiable {
    let id = UUID()
    let name: String
    let detail: String
    let icon: String
    let code: String
}

enum Samples {
    static let projects: [SampleProject] = [
        SampleProject(name: "Catch Stars", detail: "Sprites, clones, broadcasts", icon: "star.fill", code: funGame),
        SampleProject(name: "Drawing", detail: "Pen loop sample", icon: "pencil.and.scribble", code: drawing),
        SampleProject(name: "Variables", detail: "Tiny Scratch-style script", icon: "number", code: variables)
    ]

    static let variables = """
with sprite("Counter", costumes=["assets/sprite_cat.svg"], x=0, y=0):
    @when_flag_clicked
    def main():
        score = 0
        show_variable("score")
        repeat_count = 10
        for i in range(repeat_count):
            score += 1
            say_for_secs(score, 0.2)
"""

    static let drawing = """
with sprite("Pen", costumes=["assets/sprite_default.svg"], x=0, y=0):
    @when_flag_clicked
    def draw():
        pen_clear()
        pen_set_color("#4c97ff")
        pen_set_size(3)
        pen_down()
        for i in range(72):
            move(6)
            turn_right(95)
        pen_up()
"""

    static let funGame = """
with stage(costumes=["assets/backdrop_white.svg"]):
    @when_flag_clicked
    def setup_stage():
        switch_backdrop("backdrop_white")


with sprite("Player", costumes=["assets/sprite_cat.svg"], x=0, y=-140):
    @when_flag_clicked
    def setup_player():
        score = 0
        lives = 3
        game_over = 0
        show_variable("score")
        show_variable("lives")
        set_size(60)
        set_rotation_style("dont rotate")
        go_to_xy(0, -140)
        show()
        say_for_secs("Catch the stars!", 2)

    @when_flag_clicked
    def player_loop():
        while True:
            if game_over == 1:
                say("Game over!")
                stop_all()

            if key_pressed("left"):
                change_x(-8)
            if key_pressed("right"):
                change_x(8)

            if x_position() < -220:
                set_x(-220)
            if x_position() > 220:
                set_x(220)

            wait(0.02)

    @when_receive("caught")
    def on_caught():
        score += 1
        if score % 10 == 0:
            broadcast("speed_up")

    @when_receive("miss")
    def on_miss():
        lives -= 1
        if lives <= 0:
            game_over = 1
            broadcast("game_over")


with sprite("Star", costumes=["assets/sprite_default.svg"]):
    @when_flag_clicked
    def setup_star():
        speed = 4
        game_over = 0
        is_clone = 0
        hide()
        set_size(30)
        wait(0.1)

        while True:
            if game_over == 1:
                stop_this_script()
            create_clone_of("myself")
            wait(random.randint(6, 14) / 10)

    @when_receive("speed_up")
    def on_speed_up():
        if is_clone == 0:
            speed += 1

    @when_receive("game_over")
    def on_game_over():
        if is_clone == 0:
            game_over = 1

    @when_start_as_clone
    def fall():
        is_clone = 1
        go_to_xy(random.randint(-220, 220), 180)
        set_effect("color", random.randint(0, 100))
        show()

        while True:
            change_y(-speed)

            if touching("Player"):
                broadcast("caught")
                delete_this_clone()

            if y_position() < -180:
                broadcast("miss")
                delete_this_clone()

            wait(0.02)
"""
}

extension UTType {
    static var pythonScript: UTType {
        UTType(filenameExtension: "py") ?? .plainText
    }
}
