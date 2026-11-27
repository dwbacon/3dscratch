#!/usr/bin/env node
/**
 * sb3_runner.js - Execute an SB3 file and output results as JSON
 *
 * Usage: node sb3_runner.js <path-to-sb3-file> [timeout_ms]
 *
 * Output format (one JSON object per line):
 *   {"type": "say", "sprite": "Sprite1", "message": "Hello"}
 *   {"type": "think", "sprite": "Sprite1", "message": "Hmm..."}
 *   {"type": "error", "message": "Error description"}
 *   {"type": "info", "message": "Status message"}
 *
 * Exit codes:
 *   0 - Success (ran to completion or timeout)
 *   1 - Error (file not found, load error, etc.)
 */

const fs = require('fs');
const path = require('path');

// Helper to output JSON messages
function output(type, data) {
    const msg = { type, ...data };
    console.log(JSON.stringify(msg));
}

// Parse command line arguments
const args = process.argv.slice(2);
if (args.length < 1) {
    output('error', { message: 'Usage: node sb3_runner.js <path-to-sb3-file> [timeout_ms]' });
    process.exit(1);
}

const sb3Path = args[0];
const timeout = parseInt(args[1], 10) || 5000; // Default 5 seconds

// Check if file exists
if (!fs.existsSync(sb3Path)) {
    output('error', { message: `File not found: ${sb3Path}` });
    process.exit(1);
}

// Find scratch-vm - try multiple locations
const possiblePaths = [
    path.join(__dirname, '..', 'scratch-vm'),
    path.join(__dirname, '..', 'node_modules', 'scratch-vm'),
    path.join(process.cwd(), 'scratch-vm'),
    path.join(process.cwd(), 'node_modules', 'scratch-vm')
];

let VirtualMachine = null;
let vmPath = null;
const requireFailures = [];

for (const p of possiblePaths) {
    try {
        if (fs.existsSync(p)) {
            VirtualMachine = require(p);
            vmPath = p;
            break;
        }
    } catch (e) {
        requireFailures.push({
            path: p,
            message: e && e.message ? e.message : String(e),
            code: e && e.code ? e.code : null
        });
    }
}

if (!VirtualMachine) {
    if (requireFailures.length > 0) {
        output('error', {
            message: 'scratch-vm was found but could not be required',
            checked: possiblePaths,
            failures: requireFailures
        });
    } else {
        output('error', { message: 'scratch-vm not found', checked: possiblePaths });
    }
    process.exit(1);
}

output('info', { message: `Loading ${sb3Path}...` });
output('info', { message: `Timeout: ${timeout}ms` });

const vm = new VirtualMachine();

// Track if we've had any activity
let hasActivity = false;

// Listen to SAY events (looks_say, looks_sayforsecs)
vm.on('SAY', (target, type, message) => {
    hasActivity = true;
    const spriteName = target.sprite ? target.sprite.name : target.getName ? target.getName() : 'Unknown';
    if (type === 'say') {
        output('say', { sprite: spriteName, message: String(message) });
    } else if (type === 'think') {
        output('think', { sprite: spriteName, message: String(message) });
    } else {
        output('say', { sprite: spriteName, message: String(message) });
    }
});

// Listen to QUESTION events (for ask blocks)
vm.on('QUESTION', (question) => {
    hasActivity = true;
    output('question', { message: String(question) });
});

// Listen to ANSWER events
vm.on('ANSWER', (answer) => {
    hasActivity = true;
    output('answer', { message: String(answer) });
});

// Listen for visual changes (optional, useful for debugging)
vm.on('VISUAL', (target, property, oldValue, newValue) => {
    // Uncomment for verbose mode:
    // output('visual', { sprite: target.getName(), property, oldValue, newValue });
});

// Listen for variable changes (useful for debugging)
vm.on('CHANGE_VARIABLE', (target, variable, newValue, oldValue) => {
    hasActivity = true;
    output('variable', {
        sprite: target.getName(),
        variable: variable.name,
        value: newValue,
        oldValue: oldValue
    });
});

// Handle any uncaught errors
process.on('uncaughtException', (error) => {
    output('error', { message: `Uncaught exception: ${error.message}` });
    process.exit(1);
});

process.on('unhandledRejection', (reason, promise) => {
    output('error', { message: `Unhandled rejection: ${reason}` });
    process.exit(1);
});

// Load and run the SB3 file
const sb3Buffer = fs.readFileSync(sb3Path);

vm.loadProject(sb3Buffer)
    .then(() => {
        output('info', { message: 'Project loaded successfully' });
        output('info', { message: 'Starting execution...' });

        // Start the VM
        vm.start();
        vm.greenFlag();

        // Set up timeout
        setTimeout(() => {
            vm.stopAll();
            output('info', { message: 'Execution complete (timeout reached)' });
            process.exit(0);
        }, timeout);
    })
    .catch((error) => {
        output('error', { message: `Failed to load project: ${error.message}` });
        process.exit(1);
    });
