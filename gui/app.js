/**
 * Scratch Compiler GUI - JavaScript Application
 * Handles code editing, API communication, and UI interactions
 */

// Configuration
const API_BASE = 'http://localhost:8080/api';

// State
let editor = null;
let currentSB3Blob = null;
let currentSB3Base64 = null;
let scaffolding = null;
let rendererReady = false;

// DOM Elements
const elements = {
    codeEditor: null,
    consoleOutput: null,
    consoleStatus: null,
    serverStatus: null,
    previewPlaceholder: null,
    turbowarpStage: null,
    btnCompile: null,
    btnRun: null,
    btnDecompile: null,
    btnRoundtrip: null,
    btnClear: null,
    btnLoadExample: null,
    btnDownloadSB3: null,
    btnRestart: null,
    sb3FileInput: null,
    resizer: null,
    leftPanel: null,
    rightPanel: null
};

// Example Python code snippets
const examples = [
    {
        name: 'Basic Arithmetic',
        code: `# Basic arithmetic example
x = 10
y = 5
result = x + y
print(result)`
    },
    {
        name: 'Calculator',
        code: `# Simple calculator
a = 100
b = 25
sum_val = a + b
diff = a - b
product = a * b
quotient = a / b
print(sum_val)`
    },
    {
        name: 'Variables',
        code: `# Working with variables
score = 0
score = score + 10
score = score + 20
print(score)`
    },
    {
        name: 'Hello World',
        code: `# Hello World
message = "Hello, Scratch!"
print(message)`
    }
];

let currentExampleIndex = 0;

// Initialize application
document.addEventListener('DOMContentLoaded', () => {
    initializeElements();
    initializeEditor();
    initializeEventListeners();
    initializeResizer();
    initializeRenderer();
    checkServerConnection();
});

/**
 * Initialize DOM element references
 */
function initializeElements() {
    elements.codeEditor = document.getElementById('codeEditor');
    elements.consoleOutput = document.getElementById('consoleOutput');
    elements.consoleStatus = document.getElementById('consoleStatus');
    elements.serverStatus = document.getElementById('serverStatus');
    elements.previewPlaceholder = document.getElementById('previewPlaceholder');
    elements.turbowarpStage = document.getElementById('turbowarpStage');
    elements.btnCompile = document.getElementById('btnCompile');
    elements.btnRun = document.getElementById('btnRun');
    elements.btnDecompile = document.getElementById('btnDecompile');
    elements.btnRoundtrip = document.getElementById('btnRoundtrip');
    elements.btnClear = document.getElementById('btnClear');
    elements.btnLoadExample = document.getElementById('btnLoadExample');
    elements.btnDownloadSB3 = document.getElementById('btnDownloadSB3');
    elements.btnRestart = document.getElementById('btnRestart');
    elements.sb3FileInput = document.getElementById('sb3FileInput');
    elements.resizer = document.getElementById('resizer');
    elements.leftPanel = document.getElementById('leftPanel');
    elements.rightPanel = document.getElementById('rightPanel');
}

/**
 * Initialize CodeMirror editor
 */
function initializeEditor() {
    editor = CodeMirror.fromTextArea(elements.codeEditor, {
        mode: 'python',
        theme: 'dracula',
        lineNumbers: true,
        indentUnit: 4,
        tabSize: 4,
        indentWithTabs: false,
        lineWrapping: true,
        autofocus: true,
        extraKeys: {
            'Ctrl-Enter': () => compileCode(),
            'Cmd-Enter': () => compileCode(),
            'Ctrl-Shift-Enter': () => runCode(),
            'Cmd-Shift-Enter': () => runCode()
        }
    });

    editor.setSize('100%', '100%');
}

/**
 * Initialize event listeners
 */
function initializeEventListeners() {
    elements.btnCompile.addEventListener('click', compileCode);
    elements.btnRun.addEventListener('click', runCode);
    elements.btnDecompile.addEventListener('click', decompileCode);
    elements.btnRoundtrip.addEventListener('click', roundtripTest);
    elements.btnClear.addEventListener('click', clearConsole);
    elements.btnLoadExample.addEventListener('click', loadNextExample);
    elements.btnDownloadSB3.addEventListener('click', downloadSB3);
    elements.btnRestart.addEventListener('click', restartProject);
    elements.sb3FileInput.addEventListener('change', handleSB3Upload);

    // Theme toggle
    document.getElementById('themeToggle').addEventListener('click', toggleTheme);
}

/**
 * Initialize split pane resizer
 */
function initializeResizer() {
    let isResizing = false;

    elements.resizer.addEventListener('mousedown', (e) => {
        isResizing = true;
        document.body.style.cursor = 'col-resize';
        document.body.style.userSelect = 'none';
    });

    document.addEventListener('mousemove', (e) => {
        if (!isResizing) return;

        const container = document.querySelector('.split-pane');
        const containerRect = container.getBoundingClientRect();
        const newLeftWidth = e.clientX - containerRect.left - 24; // 24 for padding
        const containerWidth = containerRect.width - 48; // Total padding

        const percentage = (newLeftWidth / containerWidth) * 100;

        if (percentage > 20 && percentage < 80) {
            elements.leftPanel.style.width = `${percentage}%`;
            elements.leftPanel.style.flexGrow = '0';
            elements.leftPanel.style.flexShrink = '0';
        }
    });

    document.addEventListener('mouseup', () => {
        isResizing = false;
        document.body.style.cursor = '';
        document.body.style.userSelect = '';
    });
}

/**
 * Initialize TurboWarp renderer (Scaffolding)
 */
function initializeRenderer() {
    const ScaffoldingClass = window.Scaffolding?.Scaffolding || window.Scaffolding;
    if (!ScaffoldingClass) {
        logError('TurboWarp scaffolding not loaded. Check network access.');
        return;
    }

    scaffolding = new ScaffoldingClass();
    scaffolding.width = 480;
    scaffolding.height = 360;
    scaffolding.resizeMode = 'preserve-ratio';
    if (typeof scaffolding.setup === 'function') {
        scaffolding.setup();
    }
    scaffolding.appendTo(elements.turbowarpStage);
    rendererReady = true;
}

async function loadProjectIntoRenderer() {
    if (!rendererReady || !scaffolding) {
        logWarning('Renderer not ready.');
        return;
    }
    if (!currentSB3Blob) {
        logWarning('No SB3 loaded.');
        return;
    }

    try {
        const buffer = await currentSB3Blob.arrayBuffer();
        await scaffolding.loadProject(buffer);
        if (typeof scaffolding.greenFlag === 'function') {
            scaffolding.greenFlag();
        } else if (typeof scaffolding.start === 'function') {
            scaffolding.start();
        }
        elements.previewPlaceholder.classList.add('hidden');
        elements.turbowarpStage.classList.remove('hidden');
    } catch (error) {
        logError(`Renderer failed: ${error.message}`);
    }
}

/**
 * Check server connection
 */
async function checkServerConnection() {
    try {
        const response = await fetch(`${API_BASE}/status`, { method: 'GET' });
        if (response.ok) {
            elements.serverStatus.textContent = 'Connected';
            elements.serverStatus.className = 'text-green-400';
        } else {
            throw new Error('Server returned error');
        }
    } catch (error) {
        elements.serverStatus.textContent = 'Disconnected';
        elements.serverStatus.className = 'text-red-400';
        logError('Server not responding. Make sure server.py is running on port 8080.');
    }
}

/**
 * Compile Python code to SB3
 */
async function compileCode() {
    const code = editor.getValue();

    if (!code.trim()) {
        logError('No code to compile. Enter some Python code first.');
        return;
    }

    setLoading(elements.btnCompile, true, 'Compiling...');
    logInfo('Compiling Python code...');

    try {
        const response = await fetch(`${API_BASE}/compile`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ code })
        });

        const result = await response.json();

        if (result.success) {
            currentSB3Base64 = result.sb3_base64;
            currentSB3Blob = base64ToBlob(result.sb3_base64, 'application/x-scratch');

            logSuccess('Compilation successful!');
            logInfo(`Variables: ${result.variables || 'N/A'}`);
            logInfo(`Blocks: ${result.block_count || 'N/A'}`);
            logInfo('📁 SB3 file saved to: dist/compiled folder');

            // Enable download and preview buttons
            elements.btnDownloadSB3.disabled = false;
            elements.btnRestart.disabled = false;

            updatePreview();
            await loadProjectIntoRenderer();
        } else {
            logError(`Compilation failed: ${result.error}`);
        }
    } catch (error) {
        logError(`Network error: ${error.message}`);
        checkServerConnection();
    } finally {
        setLoading(elements.btnCompile, false, 'Compile');
    }
}

/**
 * Run compiled SB3
 */
async function runCode() {
    if (!currentSB3Base64) {
        logWarning('No compiled SB3 available. Compile your code first.');
        return;
    }

    setLoading(elements.btnRun, true, 'Running...');
    logInfo('Running SB3 in renderer...');

    try {
        await loadProjectIntoRenderer();
        logSuccess('Project running.');
    } catch (error) {
        logError(`Run failed: ${error.message}`);
    } finally {
        setLoading(elements.btnRun, false, 'Run');
    }
}

/**
 * Decompile SB3 to Python
 */
async function decompileCode() {
    if (!currentSB3Base64) {
        logWarning('No SB3 available. Compile code or load an SB3 file first.');
        return;
    }

    setLoading(elements.btnDecompile, true, 'Decompiling...');
    logInfo('Decompiling SB3 to Python...');

    try {
        const response = await fetch(`${API_BASE}/decompile`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ sb3_base64: currentSB3Base64 })
        });

        const result = await response.json();

        if (result.success) {
            logSuccess('Decompilation successful!');
            logInfo('Decompiled Python code:');
            log(result.python_code, 'text-gray-300');

            // Optionally load decompiled code into editor
            if (confirm('Load decompiled code into editor?')) {
                editor.setValue(result.python_code);
            }
        } else {
            logError(`Decompilation failed: ${result.error}`);
        }
    } catch (error) {
        logError(`Network error: ${error.message}`);
        checkServerConnection();
    } finally {
        setLoading(elements.btnDecompile, false, 'Decompile');
    }
}

/**
 * Run roundtrip test
 */
async function roundtripTest() {
    const code = editor.getValue();

    if (!code.trim()) {
        logError('No code for roundtrip test. Enter some Python code first.');
        return;
    }

    setLoading(elements.btnRoundtrip, true, 'Testing...');
    logInfo('Running roundtrip test (Python -> SB3 -> Python)...');

    try {
        const response = await fetch(`${API_BASE}/roundtrip`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ code })
        });

        const result = await response.json();

        if (result.success) {
            logSuccess('Roundtrip test completed!');
            logInfo('Original code:');
            log(result.original_code, 'text-gray-400');
            logInfo('Decompiled code:');
            log(result.decompiled_code, 'text-gray-300');

            if (result.match) {
                logSuccess('Roundtrip test PASSED - codes are equivalent!');
            } else {
                logWarning('Roundtrip test completed with differences (may be formatting).');
            }
        } else {
            logError(`Roundtrip test failed: ${result.error}`);
        }
    } catch (error) {
        logError(`Network error: ${error.message}`);
        checkServerConnection();
    } finally {
        setLoading(elements.btnRoundtrip, false, 'Roundtrip Test');
    }
}

/**
 * Handle SB3 file upload
 */
function handleSB3Upload(event) {
    const file = event.target.files[0];
    if (!file) return;

    logInfo(`Loading SB3 file: ${file.name}`);

    const reader = new FileReader();
    reader.onload = (e) => {
        const base64 = btoa(
            new Uint8Array(e.target.result)
                .reduce((data, byte) => data + String.fromCharCode(byte), '')
        );

        currentSB3Base64 = base64;
        currentSB3Blob = file;

        logSuccess(`Loaded ${file.name} (${(file.size / 1024).toFixed(2)} KB)`);

        elements.btnDownloadSB3.disabled = false;
        elements.btnRestart.disabled = false;

        updatePreview();
        loadProjectIntoRenderer();
    };
    reader.onerror = () => {
        logError('Failed to read SB3 file.');
    };
    reader.readAsArrayBuffer(file);

    // Reset input
    event.target.value = '';
}

/**
 * Download current SB3
 */
function downloadSB3() {
    if (!currentSB3Blob) {
        logError('No SB3 to download.');
        return;
    }

    const url = URL.createObjectURL(currentSB3Blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'compiled_project.sb3';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);

    logInfo('SB3 file downloaded.');
}

/**
 * Restart the project in the renderer
 */
async function restartProject() {
    if (!currentSB3Base64) {
        logError('No SB3 to restart.');
        return;
    }
    logInfo('Restarting project...');
    await loadProjectIntoRenderer();
}

/**
 * Update the preview panel
 */
function updatePreview() {
    if (currentSB3Base64) {
        elements.previewPlaceholder.innerHTML = `
            <div class="text-center">
                <svg class="w-16 h-16 mx-auto mb-4 text-green-500" fill="currentColor" viewBox="0 0 24 24">
                    <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-2 15l-5-5 1.41-1.41L10 14.17l7.59-7.59L19 8l-9 9z"/>
                </svg>
                <p class="text-lg font-medium text-green-400">SB3 Ready</p>
                <p class="text-sm mt-2 text-gray-400">Click \"Run\" or \"Restart\" to play</p>
            </div>
        `;
        elements.previewPlaceholder.classList.remove('hidden');
        elements.turbowarpStage.classList.add('hidden');
    } else {
        elements.previewPlaceholder.innerHTML = `
            <div class="text-center">
                <svg class="w-16 h-16 mx-auto mb-4 text-gray-600" fill="currentColor" viewBox="0 0 24 24">
                    <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-2 15l-5-5 1.41-1.41L10 14.17l7.59-7.59L19 8l-9 9z"/>
                </svg>
                <p class="text-lg font-medium">No SB3 loaded</p>
                <p class="text-sm mt-2">Compile your Python code or load an SB3 file</p>
            </div>
        `;
        elements.previewPlaceholder.classList.remove('hidden');
        elements.turbowarpStage.classList.add('hidden');
    }
}

/**
 * Load next example code
 */
function loadNextExample() {
    const example = examples[currentExampleIndex];
    editor.setValue(example.code);
    logInfo(`Loaded example: ${example.name}`);

    currentExampleIndex = (currentExampleIndex + 1) % examples.length;
}

/**
 * Clear console output
 */
function clearConsole() {
    elements.consoleOutput.innerHTML = '';
    logInfo('Console cleared.');
}

/**
 * Toggle dark/light theme
 */
function toggleTheme() {
    document.body.classList.toggle('bg-gray-100');
    document.body.classList.toggle('bg-gray-900');
    document.body.classList.toggle('text-gray-900');
    document.body.classList.toggle('text-gray-100');

    // For full theme support, you'd toggle more classes
    logInfo('Theme toggled. (Note: Full light mode not fully implemented)');
}

// Console logging helpers
function log(message, className = '') {
    const line = document.createElement('div');
    line.className = className;
    line.textContent = message;
    elements.consoleOutput.appendChild(line);
    elements.consoleOutput.scrollTop = elements.consoleOutput.scrollHeight;
}

function logInfo(message) {
    log(`[INFO] ${message}`, 'console-info');
    elements.consoleStatus.textContent = message.substring(0, 50);
}

function logSuccess(message) {
    log(`[SUCCESS] ${message}`, 'console-success');
    elements.consoleStatus.textContent = message.substring(0, 50);
}

function logError(message) {
    log(`[ERROR] ${message}`, 'console-error');
    elements.consoleStatus.textContent = 'Error occurred';
}

function logWarning(message) {
    log(`[WARN] ${message}`, 'text-yellow-400');
    elements.consoleStatus.textContent = message.substring(0, 50);
}

// Utility functions
function setLoading(button, loading, text) {
    if (loading) {
        button.disabled = true;
        button.innerHTML = `<span class="spinner mr-2"></span><span>${text}</span>`;
    } else {
        button.disabled = false;
        // Restore original button content
        const icons = {
            'Compile': '<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 9l3 3-3 3m5 0h3M5 20h14a2 2 0 002-2V6a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z"/></svg>',
            'Run': '<svg class="w-4 h-4" fill="currentColor" viewBox="0 0 20 20"><path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM9.555 7.168A1 1 0 008 8v4a1 1 0 001.555.832l3-2a1 1 0 000-1.664l-3-2z" clip-rule="evenodd"/></svg>',
            'Decompile': '<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 19l-7-7m0 0l7-7m-7 7h18"/></svg>',
            'Roundtrip Test': '<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"/></svg>'
        };
        button.innerHTML = `${icons[text] || ''}<span>${text}</span>`;
        button.classList.add('flex', 'items-center', 'space-x-2');
    }
}

function base64ToBlob(base64, mimeType) {
    const byteCharacters = atob(base64);
    const byteNumbers = new Array(byteCharacters.length);
    for (let i = 0; i < byteCharacters.length; i++) {
        byteNumbers[i] = byteCharacters.charCodeAt(i);
    }
    const byteArray = new Uint8Array(byteNumbers);
    return new Blob([byteArray], { type: mimeType });
}

// Periodic server health check
setInterval(checkServerConnection, 30000);
