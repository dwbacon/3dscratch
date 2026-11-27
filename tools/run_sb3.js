#!/usr/bin/env node
/**
 * Simple SB3 runner using scratch-vm
 * Usage: node run_sb3.js <path-to-sb3-file>
 */

const fs = require('fs');
const path = require('path');

function loadScratchVm() {
    const possiblePaths = [
        path.join(__dirname, '..', 'scratch-vm'),
        path.join(__dirname, '..', 'node_modules', 'scratch-vm'),
        path.join(process.cwd(), 'scratch-vm'),
        path.join(process.cwd(), 'node_modules', 'scratch-vm')
    ];
    const failures = [];

    for (const candidate of possiblePaths) {
        if (!fs.existsSync(candidate)) {
            continue;
        }
        try {
            return { VirtualMachine: require(candidate), vmPath: candidate };
        } catch (error) {
            failures.push({
                path: candidate,
                message: error && error.message ? error.message : String(error),
                code: error && error.code ? error.code : null
            });
        }
    }

    if (failures.length > 0) {
        console.error('scratch-vm was found but could not be required.');
        console.error(JSON.stringify({ checked: possiblePaths, failures }, null, 2));
    } else {
        console.error('scratch-vm not found.');
        console.error(JSON.stringify({ checked: possiblePaths }, null, 2));
    }
    process.exit(1);
}

if (process.argv.length < 3) {
    console.error('Usage: node run_sb3.js <path-to-sb3-file>');
    process.exit(1);
}

const sb3Path = process.argv[2];

if (!fs.existsSync(sb3Path)) {
    console.error(`File not found: ${sb3Path}`);
    process.exit(1);
}

console.log(`Loading ${sb3Path}...`);

const { VirtualMachine } = loadScratchVm();
const vm = new VirtualMachine();

// Listen to some events
vm.on('SAY', (target, type, message) => {
    console.log(`[SAY] ${target.sprite.name}: ${message}`);
});

vm.on('QUESTION', (question) => {
    console.log(`[QUESTION] ${question}`);
});

vm.on('ANSWER', (answer) => {
    console.log(`[ANSWER] ${answer}`);
});

// Load the SB3 file
const sb3Buffer = fs.readFileSync(sb3Path);

vm.loadProject(sb3Buffer)
    .then(() => {
        console.log('Project loaded successfully!');
        console.log('Starting execution...\n');

        // Start the VM
        vm.start();
        vm.greenFlag();

        // Let it run for 5 seconds then stop
        setTimeout(() => {
            vm.stopAll();
            console.log('\nExecution complete.');
            process.exit(0);
        }, 5000);
    })
    .catch((error) => {
        console.error('Error loading project:', error);
        process.exit(1);
    });
