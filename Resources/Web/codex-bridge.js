(function () {
  if (window.__scratchCodexInstalled) return;

  const TOOLS = [
    ["compile_current", "Compile Python DSL to SB3"],
    ["inspect_current", "Inspect generated SB3 structure"],
    ["load_generated", "Load generated SB3 into TurboWarp"],
    ["decompile_current", "Decompile current SB3 to Python"],
    ["roundtrip_current", "Round-trip check Python -> SB3 -> Python"],
    ["export_context", "Export Codex project context"],
    ["editor_green_flag", "Run project"],
    ["editor_pause", "Pause project"],
    ["editor_stop", "Stop project"],
    ["editor_restart", "Restart project"],
    ["editor_status", "Read editor/bridge status"],
    ["editor_snapshot", "Read visible editor summary"],
    ["stage_screenshot", "Capture stage screenshot"],
    ["stage_large", "Toggle large/full stage"],
    ["force_autosave", "Save current editor project now"],
    ["project_title", "Read project title"],
    ["sprite_snapshot", "Read visible sprite/stage labels"]
  ];

  function postStatus(text) {
    window.__scratchCodexStatus = text;
    if (window.webkit && window.webkit.messageHandlers && window.webkit.messageHandlers.codexBridge) {
      window.webkit.messageHandlers.codexBridge.postMessage({ type: "status", text });
    }
  }

  let nativeRequestCounter = 0;
  const nativeRequests = new Map();

  function nativeBridgeAvailable() {
    return Boolean(
      window.webkit &&
      window.webkit.messageHandlers &&
      window.webkit.messageHandlers.codexBridge
    );
  }

  function sendNative(action, payload = {}) {
    return new Promise((resolve, reject) => {
      if (!nativeBridgeAvailable()) {
        reject(new Error("ScratchCodex native bridge is not available"));
        return;
      }
      const id = `scratchcodex-${Date.now()}-${++nativeRequestCounter}`;
      nativeRequests.set(id, { resolve, reject });
      window.webkit.messageHandlers.codexBridge.postMessage({
        type: "nativeCommand",
        id,
        action,
        payload
      });
      window.setTimeout(() => {
        if (!nativeRequests.has(id)) return;
        nativeRequests.delete(id);
        reject(new Error(`${action} timed out`));
      }, 15000);
    });
  }

  window.__scratchCodexNativeResolve = (id, payload) => {
    const request = nativeRequests.get(id);
    if (!request) return;
    nativeRequests.delete(id);
    request.resolve(payload);
  };

  function textForElement(el) {
    return [
      el.getAttribute && el.getAttribute("aria-label"),
      el.getAttribute && el.getAttribute("title"),
      el.getAttribute && el.getAttribute("alt"),
      el.textContent
    ].filter(Boolean).join(" ").trim().toLowerCase();
  }

  function isVisibleElement(el) {
    if (!el || !el.getBoundingClientRect) return false;
    const style = window.getComputedStyle(el);
    if (style.display === "none" || style.visibility === "hidden" || style.opacity === "0") return false;
    const rect = el.getBoundingClientRect();
    return rect.width > 0 && rect.height > 0;
  }

  function clickByTextOrLabel(terms) {
    const lowerTerms = terms.map((term) => term.toLowerCase());
    const elements = Array.from(document.querySelectorAll("button, [role=button], img, div, span"));
    for (const el of elements) {
      const text = textForElement(el);
      if (!text) continue;
      if (lowerTerms.some((term) => text === term || text.includes(term))) {
        el.click();
        return true;
      }
    }
    return false;
  }

  function readProjectTitle() {
    const titleInput = document.querySelector(
      'input[placeholder*="Project"], input[aria-label*="Project"], input[class*="project-title"]'
    );
    return (titleInput && titleInput.value) || document.title || "";
  }

  function getVM() {
    return window.vm || (window.Scratch && window.Scratch.vm) || null;
  }

  function saveProjectBase64() {
    const vm = getVM();
    if (!vm || typeof vm.saveProjectSb3 !== "function") {
      return Promise.reject(new Error("Scratch VM is not ready"));
    }
    return Promise.resolve(vm.saveProjectSb3("base64"));
  }

  let autosaveTimer = null;
  let autosaveInFlight = false;
  let autosaveQueued = false;
  let autosaveSuppressedUntil = Date.now() + 2500;

  function autosaveNow() {
    if (autosaveInFlight) {
      autosaveQueued = true;
      return Promise.resolve({ success: true, queued: true });
    }
    autosaveInFlight = true;
    autosaveQueued = false;
    return saveProjectBase64()
      .then((base64) => sendNative("autosave_project", {
        base64,
        title: readProjectTitle()
      }))
      .then((result) => {
        window.__scratchCodexProjectStatus = result;
        postStatus(result && result.success ? "Project autosaved." : "Project autosave failed.");
        return result;
      })
      .catch((error) => {
        postStatus(`Project autosave failed: ${error.message}`);
        return { success: false, error: error.message };
      })
      .finally(() => {
        autosaveInFlight = false;
        if (autosaveQueued) {
          autosaveQueued = false;
          window.setTimeout(autosaveNow, 300);
        }
      });
  }

  function scheduleAutosave() {
    if (Date.now() < autosaveSuppressedUntil) return;
    window.clearTimeout(autosaveTimer);
    autosaveTimer = window.setTimeout(autosaveNow, 1200);
  }

  function installAutosave() {
    const vm = getVM();
    if (!vm || typeof vm.on !== "function") {
      window.setTimeout(installAutosave, 400);
      return;
    }
    if (window.__scratchCodexAutosaveInstalled) return;
    window.__scratchCodexAutosaveInstalled = true;
    vm.on("PROJECT_CHANGED", scheduleAutosave);
    if (vm.runtime && typeof vm.runtime.on === "function") {
      vm.runtime.on("PROJECT_LOADED", () => {
        autosaveSuppressedUntil = Date.now() + 2500;
      });
    }
    postStatus("Codex tools ready. Project autosave enabled.");
  }

  function visibleLabels() {
    return Array.from(document.querySelectorAll("input, [aria-label], [title], div, span"))
      .filter(isVisibleElement)
      .map((el) => (
        el.value ||
        (el.getAttribute && el.getAttribute("aria-label")) ||
        (el.getAttribute && el.getAttribute("title")) ||
        el.textContent ||
        ""
      ).trim())
      .filter((text) => text && text.length < 100)
      .filter((text, index, arr) => arr.indexOf(text) === index)
      .slice(0, 120);
  }

  function visibleBodyText() {
    return Array.from(document.querySelectorAll("body *"))
      .filter(isVisibleElement)
      .map((el) => el.innerText || el.textContent || "")
      .filter(Boolean)
      .join("\n")
      .slice(0, 3000);
  }

  function crashText() {
    return visibleBodyText().toLowerCase();
  }

  function snapshot() {
    return {
      title: readProjectTitle(),
      url: location.href,
      documentTitle: document.title,
      scratchCodexStatus: window.__scratchCodexStatus || "connected",
      crashed: crashText().includes("oops! something went wrong") || crashText().includes("page has crashed"),
      stageCanvasCount: Array.from(document.querySelectorAll("canvas"))
        .filter((canvas) => {
          const rect = canvas.getBoundingClientRect();
          return rect.width >= 200 && rect.height >= 150;
        }).length,
      visibleTextSample: visibleBodyText(),
      labels: visibleLabels()
    };
  }

  function firstCanvasDataURL() {
    const canvases = Array.from(document.querySelectorAll("canvas"));
    const stageLike = canvases
      .map((canvas) => ({ canvas, rect: canvas.getBoundingClientRect() }))
      .filter((item) => item.rect.width >= 200 && item.rect.height >= 150)
      .sort((a, b) => (b.rect.width * b.rect.height) - (a.rect.width * a.rect.height));
    const canvas = (stageLike[0] || {}).canvas || canvases[0];
    if (!canvas) return null;
    return canvas.toDataURL("image/png");
  }

  let snapshotInterval = null;

  function requestRendererSnapshot() {
    const vm = getVM();
    const renderer = vm && (vm.renderer || (vm.runtime && vm.runtime.renderer));
    if (!renderer || typeof renderer.requestSnapshot !== "function") return;
    renderer.requestSnapshot((dataURL) => {
      window.__scratchCodexLastStageSnapshot = dataURL;
      window.__scratchCodexLastStageSnapshotAt = Date.now();
    });
  }

  function installSnapshotCache() {
    if (snapshotInterval) return;
    requestRendererSnapshot();
    snapshotInterval = window.setInterval(requestRendererSnapshot, 1200);
  }

  function clickTermsForAction(action) {
    return {
      stage_large: ["switch to large stage", "switch to full stage", "large stage", "full screen"]
    }[action] || [];
  }

  function projectLooksReady() {
    const vm = getVM();
    const runtime = vm && vm.runtime;
    const renderer = vm && (vm.renderer || (runtime && runtime.renderer));
    const targets = runtime && Array.isArray(runtime.targets) ? runtime.targets : [];
    const hasStage = targets.some(target => target && target.isStage);
    const hasSprite = targets.some(target => target && !target.isStage);
    const hasStageCanvas = Array.from(document.querySelectorAll("canvas")).some(canvas => {
      const rect = canvas.getBoundingClientRect();
      return rect.width >= 200 && rect.height >= 150;
    });
    return Boolean(vm && runtime && renderer && hasStage && hasSprite && hasStageCanvas);
  }

  async function waitForProjectReady(timeoutMs = 3000) {
    const startedAt = Date.now();
    while (Date.now() - startedAt < timeoutMs) {
      if (projectLooksReady()) {
        return { ready: true, waited_ms: Date.now() - startedAt };
      }
      await new Promise(resolve => window.setTimeout(resolve, 100));
    }
    return { ready: projectLooksReady(), waited_ms: Date.now() - startedAt };
  }

  function startProject() {
    const vm = getVM();
    if (vm && typeof vm.greenFlag === "function") {
      vm.greenFlag();
      postStatus("Started project through Scratch VM.");
      return { started: true, method: "vm.greenFlag" };
    }
    const clicked = clickByTextOrLabel(["green flag", "go"]);
    postStatus(clicked ? "Started project by green flag button." : "Could not start project.");
    return { started: clicked, method: "button" };
  }

  async function execute(action, payload = {}) {
    try {
      if (action === "editor_green_flag") {
        const start = startProject();
        return { success: start.started, action, green_flag_method: start.method };
      }
      if (action === "editor_restart") {
        clickByTextOrLabel(["stop"]);
        setTimeout(() => startProject(), payload.delay || 120);
        postStatus("Restart requested.");
        return { success: true, action };
      }
      if (action === "editor_pause") {
        const ok = clickByTextOrLabel(["pause"]);
        postStatus(ok ? "Paused project." : "Could not find pause.");
        return { success: ok, action };
      }
      if (action === "editor_stop") {
        const ok = clickByTextOrLabel(["stop"]);
        postStatus(ok ? "Stopped project." : "Could not find stop.");
        return { success: ok, action };
      }
      if (action === "editor_status") {
        postStatus("Status read by Codex.");
        return {
          success: true,
          action,
          status: "connected",
          url: location.href,
          title: document.title,
          tools: TOOLS.map(([name, label]) => ({ name, label }))
        };
      }
      if (action === "editor_snapshot") {
        postStatus("Editor snapshot captured.");
        return { success: true, action, snapshot: snapshot() };
      }
      if (action === "stage_screenshot") {
        const shouldRun = payload.run !== false && payload.green_flag !== false;
        const readiness = await waitForProjectReady(payload.project_ready_timeout_ms || 3000);
        let start = { started: false, method: "skipped" };
        if (shouldRun) {
          start = startProject();
          await new Promise(resolve => window.setTimeout(resolve, payload.capture_delay_ms || 350));
        }
        requestRendererSnapshot();
        await new Promise(resolve => window.setTimeout(resolve, payload.snapshot_delay_ms || 80));
        const dataURL = window.__scratchCodexLastStageSnapshot || firstCanvasDataURL();
        postStatus(dataURL ? "Stage screenshot captured." : "No stage canvas found.");
        return {
          success: Boolean(dataURL),
          action,
          green_flag_started: shouldRun ? start.started : false,
          green_flag_method: shouldRun ? start.method : "skipped",
          project_ready: readiness.ready,
          project_ready_wait_ms: readiness.waited_ms,
          capture_delay_ms: shouldRun ? (payload.capture_delay_ms || 350) : 0,
          data_url: dataURL,
          snapshot_age_ms: window.__scratchCodexLastStageSnapshotAt ?
            Date.now() - window.__scratchCodexLastStageSnapshotAt :
            null
        };
      }
      if (action === "force_autosave") {
        autosaveNow();
        postStatus("Project autosave requested.");
        return { success: true, action, status: "requested" };
      }
      if (action === "project_title") {
        postStatus("Project title read.");
        return { success: true, action, title: readProjectTitle() };
      }
      if (action === "sprite_snapshot") {
        postStatus("Sprite pane labels captured.");
        return { success: true, action, labels: visibleLabels() };
      }

      const terms = clickTermsForAction(action);
      if (terms.length) {
        const ok = clickByTextOrLabel(terms);
        postStatus(ok ? `${action} executed.` : `${action} target not found.`);
        return { success: ok, action };
      }
      return { success: false, action, error: "Unknown in-editor action" };
    } catch (error) {
      postStatus(`Tool failed: ${error.message}`);
      return { success: false, action, error: error.message };
    }
  }

  window.__scratchCodexInstalled = true;
  window.__scratchCodexTools = TOOLS.map(([name, label]) => ({ name, label }));
  window.__scratchCodexBridgeExecute = execute;
  window.__scratchCodexProjectsList = () => sendNative("list_projects");
  window.__scratchCodexLoadProject = (project) => sendNative("load_project", project || {});
  window.__scratchCodexAutosaveNow = autosaveNow;
  installAutosave();
  installSnapshotCache();
  postStatus("Codex tools ready.");
})();
