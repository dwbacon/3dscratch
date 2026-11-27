#!/usr/bin/env node
/**
 * scratchpy headless harness.
 *
 * Loads an .sb3 into TurboWarp's scratch-vm, steps it frame-by-frame on a
 * virtual clock (so `wait`, `timer`, and glides are deterministic), and prints
 * ONE JSON object describing the final state:
 *
 *   { ok, frames, simulatedMs, wallMs, idle, says:[], errors:[],
 *     targets: { <name>: { variables:{}, lists:{}, x, y, direction, size, visible, costume, clones } },
 *     pen: { lines, points, clears, stamps, png? } }
 *
 * Usage:
 *   node runtime/harness.js project.sb3 [options]
 *     --frames N         max frames to simulate (default 600 = 10s @ 60fps)
 *     --fps N            frames per simulated second (default 30, Scratch's rate)
 *     --until-idle       stop as soon as no scripts are running (default on)
 *     --no-until-idle    always run the full frame budget
 *     --png out.png      rasterize the pen layer to a PNG at the end
 *     --png-every N      also write out-<frame>.png every N frames
 *     --keys SPEC        key script: "10:right:down,40:right:up,50:space:tap"
 *     --mouse SPEC       mouse script: "5:100:-20:down,8:100:-20:up"
 *     --answer TEXT      answer to every "ask and wait"
 *     --interpreter      disable TurboWarp's JIT compiler (plain Scratch speed)
 *     --max-wall-ms N    abort after N real milliseconds (default 60000)
 *     --trace            stream say/variable events as they happen (stderr)
 *     --seed N           seed for Math.random (default 1; 0 = real randomness)
 *     --full-lists       include every item of long lists (default: first 50 + length)
 */
'use strict';

const fs = require('fs');
const path = require('path');
const zlib = require('zlib');

// The VM checks document.hidden before drawing; we never draw a real canvas.
global.document = global.document || {hidden: true};

function emit (obj) {
    // Synchronous write: process.exit() would otherwise truncate large output.
    fs.writeSync(1, JSON.stringify(obj) + '\n');
}

function fail (message, extra) {
    emit({ok: false, error: message, ...extra});
    process.exit(1);
}

function loadVM () {
    const candidates = [
        path.join(__dirname, '..', 'node_modules', 'scratch-vm'),
        path.join(__dirname, '..', 'scratch-vm')
    ];
    const failures = [];
    for (const candidate of candidates) {
        if (!fs.existsSync(path.join(candidate, 'package.json'))) continue;
        try {
            return require(candidate);
        } catch (e) {
            failures.push({path: candidate, message: String(e && e.message || e)});
        }
    }
    fail('scratch-vm is not installed. Run `npm install` in the project root.', {failures});
}

function parseArgs (argv) {
    const opts = {
        file: null, frames: 600, fps: 30, untilIdle: true, png: null, pngEvery: 0,
        keys: [], mouse: [], answer: '', compiler: true, maxWallMs: 60000, trace: false, seed: 1,
        fullLists: false
    };
    for (let i = 0; i < argv.length; i++) {
        const a = argv[i];
        const next = () => argv[++i];
        if (a === '--frames') opts.frames = parseInt(next(), 10);
        else if (a === '--fps') opts.fps = parseFloat(next());
        else if (a === '--until-idle') opts.untilIdle = true;
        else if (a === '--no-until-idle') opts.untilIdle = false;
        else if (a === '--png') opts.png = next();
        else if (a === '--png-every') opts.pngEvery = parseInt(next(), 10);
        else if (a === '--keys') opts.keys = parseEvents(next(), 3);
        else if (a === '--mouse') opts.mouse = parseEvents(next(), 4);
        else if (a === '--answer') opts.answer = next();
        else if (a === '--interpreter') opts.compiler = false;
        else if (a === '--max-wall-ms') opts.maxWallMs = parseInt(next(), 10);
        else if (a === '--trace') opts.trace = true;
        else if (a === '--seed') opts.seed = parseInt(next(), 10);
        else if (a === '--full-lists') opts.fullLists = true;
        else if (!opts.file) opts.file = a;
        else fail(`Unknown argument: ${a}`);
    }
    if (!opts.file) fail('Usage: harness.js project.sb3 [--frames N] [--png out.png] ...');
    return opts;
}

function parseEvents (spec, arity) {
    if (!spec) return [];
    return spec.split(',').filter(Boolean).map(part => {
        const bits = part.split(':');
        if (bits.length !== arity) fail(`Bad event "${part}" (expected ${arity} ':'-separated fields)`);
        return {frame: parseInt(bits[0], 10), args: bits.slice(1)};
    });
}

// ---------------------------------------------------------------------------
// Pen layer: a software rasterizer that mimics Scratch's round-capped lines.
// ---------------------------------------------------------------------------
class PenCanvas {
    constructor (width = 480, height = 360, raster = true) {
        this.raster = raster;
        this.width = width;
        this.height = height;
        this.pixels = new Float32Array(width * height * 4); // premultiplied RGBA 0..1
        this.stats = {lines: 0, points: 0, clears: 0, stamps: 0};
    }
    clear () {
        this.pixels.fill(0);
        this.stats.clears++;
    }
    _blend (px, py, r, g, b, a) {
        const i = (py * this.width + px) * 4;
        const p = this.pixels;
        const inv = 1 - a;
        p[i] = r * a + p[i] * inv;
        p[i + 1] = g * a + p[i + 1] * inv;
        p[i + 2] = b * a + p[i + 2] * inv;
        p[i + 3] = a + p[i + 3] * inv;
    }
    line (attrs, x0, y0, x1, y1) {
        if (!this.raster) return;
        const [r, g, b, a] = attrs.color4f || [0, 0, 1, 1];
        if (a <= 0) return;
        const radius = Math.max(0.5, (attrs.diameter || 1) / 2);
        // Stage -> pixel space (pixel centers at +0.5).
        const ax = x0 + this.width / 2, ay = this.height / 2 - y0;
        const bx = x1 + this.width / 2, by = this.height / 2 - y1;
        const minX = Math.max(0, Math.floor(Math.min(ax, bx) - radius));
        const maxX = Math.min(this.width - 1, Math.ceil(Math.max(ax, bx) + radius));
        const minY = Math.max(0, Math.floor(Math.min(ay, by) - radius));
        const maxY = Math.min(this.height - 1, Math.ceil(Math.max(ay, by) + radius));
        const dx = bx - ax, dy = by - ay;
        const lenSq = dx * dx + dy * dy;
        const r2 = radius * radius;
        for (let py = minY; py <= maxY; py++) {
            const cy = py + 0.5;
            for (let px = minX; px <= maxX; px++) {
                const cx = px + 0.5;
                let t = lenSq > 0 ? ((cx - ax) * dx + (cy - ay) * dy) / lenSq : 0;
                if (t < 0) t = 0; else if (t > 1) t = 1;
                const ex = ax + t * dx - cx, ey = ay + t * dy - cy;
                if (ex * ex + ey * ey <= r2) this._blend(px, py, r, g, b, a);
            }
        }
    }
    toPNG () {
        const {width, height, pixels} = this;
        const raw = Buffer.alloc((width * 4 + 1) * height);
        for (let y = 0; y < height; y++) {
            raw[y * (width * 4 + 1)] = 0; // filter: none
            for (let x = 0; x < width; x++) {
                const i = (y * width + x) * 4;
                const a = pixels[i + 3];
                // Composite over white (Scratch's default stage) so PNGs look like the real thing.
                const o = y * (width * 4 + 1) + 1 + x * 4;
                raw[o] = Math.round((pixels[i] + (1 - a)) * 255);
                raw[o + 1] = Math.round((pixels[i + 1] + (1 - a)) * 255);
                raw[o + 2] = Math.round((pixels[i + 2] + (1 - a)) * 255);
                raw[o + 3] = 255;
            }
        }
        return encodePNG(width, height, raw);
    }
}

const CRC_TABLE = (() => {
    const t = new Uint32Array(256);
    for (let n = 0; n < 256; n++) {
        let c = n;
        for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
        t[n] = c >>> 0;
    }
    return t;
})();
function crc32 (buf) {
    let c = 0xffffffff;
    for (let i = 0; i < buf.length; i++) c = CRC_TABLE[(c ^ buf[i]) & 0xff] ^ (c >>> 8);
    return (c ^ 0xffffffff) >>> 0;
}
function pngChunk (type, data) {
    const len = Buffer.alloc(4);
    len.writeUInt32BE(data.length);
    const td = Buffer.concat([Buffer.from(type, 'ascii'), data]);
    const crc = Buffer.alloc(4);
    crc.writeUInt32BE(crc32(td));
    return Buffer.concat([len, td, crc]);
}
function encodePNG (width, height, raw) {
    const ihdr = Buffer.alloc(13);
    ihdr.writeUInt32BE(width, 0);
    ihdr.writeUInt32BE(height, 4);
    ihdr[8] = 8; ihdr[9] = 6; ihdr[10] = 0; ihdr[11] = 0; ihdr[12] = 0;
    return Buffer.concat([
        Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]),
        pngChunk('IHDR', ihdr),
        pngChunk('IDAT', zlib.deflateSync(raw)),
        pngChunk('IEND', Buffer.alloc(0))
    ]);
}

/**
 * A stand-in for scratch-render. Pen calls are rasterized; everything else is
 * a cheap no-op that returns a sensible value so the VM never crashes.
 */
function makeFakeRenderer (canvas) {
    let nextId = 1;
    const impl = {
        useHighQualityRender: false,
        offscreenTouching: false,
        createPenSkin: () => nextId++,
        createDrawable: () => nextId++,
        createSVGSkin: () => nextId++,
        createBitmapSkin: () => nextId++,
        createTextSkin: () => nextId++,
        penLine: (_skin, attrs, x0, y0, x1, y1) => { canvas.stats.lines++; canvas.line(attrs, x0, y0, x1, y1); },
        penPoint: (_skin, attrs, x, y) => { canvas.stats.points++; canvas.line(attrs, x, y, x, y); },
        penClear: () => canvas.clear(),
        penStamp: () => { canvas.stats.stamps++; },
        getFencedPositionOfDrawable: (_id, pos) => pos,
        getNativeSize: () => [480, 360],
        getSkinSize: () => [0, 0],
        getCurrentSkinSize: () => [0, 0],
        getSkinRotationCenter: () => [0, 0],
        getBounds: () => ({left: 0, right: 0, top: 0, bottom: 0, width: 0, height: 0}),
        getBoundsForBubble: () => ({left: 0, right: 0, top: 0, bottom: 0}),
        getDrawableOrder: () => 0,
        setDrawableOrder: () => 0,
        isTouchingDrawables: () => false,
        isTouchingColor: () => false,
        drawableTouching: () => false,
        pick: () => -1,
        extractColor: () => null,
        draw: () => {}
    };
    return new Proxy(impl, {
        get (target, prop) {
            if (prop in target) return target[prop];
            if (typeof prop === 'symbol') return undefined;
            return () => undefined;
        },
        set (target, prop, value) {
            target[prop] = value;
            return true;
        }
    });
}

// ---------------------------------------------------------------------------

function serializeValue (v) {
    if (typeof v === 'number' || typeof v === 'boolean') return v;
    return String(v);
}

function snapshotTargets (vm, fullLists) {
    const out = {};
    const runtime = vm.runtime;
    for (const target of runtime.targets) {
        if (!target.isOriginal) continue;
        const name = target.getName();
        const entry = {variables: {}, lists: {}};
        for (const variable of Object.values(target.variables)) {
            if (variable.type === 'list') {
                const items = variable.value;
                entry.lists[variable.name] = (fullLists || items.length <= 50) ?
                    items.map(serializeValue) :
                    {length: items.length, head: items.slice(0, 50).map(serializeValue)};
            }
            else if (variable.type === 'broadcast_msg') continue;
            else entry.variables[variable.name] = serializeValue(variable.value);
        }
        if (!target.isStage) {
            Object.assign(entry, {
                x: target.x, y: target.y, direction: target.direction, size: target.size,
                visible: target.visible, costume: target.getCostumes()[target.currentCostume]?.name ?? null,
                clones: target.sprite.clones.length - 1
            });
        } else {
            entry.backdrop = target.getCostumes()[target.currentCostume]?.name ?? null;
        }
        out[name] = entry;
    }
    return out;
}

let reseedRandom = () => {};

async function main () {
    const opts = parseArgs(process.argv.slice(2));
    if (!fs.existsSync(opts.file)) fail(`File not found: ${opts.file}`);

    if (opts.seed) {
        // mulberry32: deterministic `pick random` so runs are reproducible.
        let state = opts.seed >>> 0;
        // Re-seeded just before the green flag: loading a project draws random
        // block ids, so without this the game's random stream would depend on
        // how many blocks the project has.
        reseedRandom = () => { state = opts.seed >>> 0; };
        Math.random = () => {
            state = (state + 0x6D2B79F5) >>> 0;
            let t = state;
            t = Math.imul(t ^ (t >>> 15), t | 1);
            t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
            return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
        };
    }
    const VirtualMachine = loadVM();
    const vm = new VirtualMachine();
    const runtime = vm.runtime;
    const says = [];
    const errors = [];
    const trace = (obj) => opts.trace && process.stderr.write(JSON.stringify(obj) + '\n');

    // Silence the VM's own console logging; collect errors instead.
    const log = require(path.join(path.dirname(require.resolve('scratch-vm/package.json', {paths: [path.join(__dirname, '..')]})), 'src', 'util', 'log.js'));
    for (const level of ['log', 'info', 'debug', 'warn']) log[level] = () => {};
    log.error = (...a) => errors.push(a.map(String).join(' '));

    let frame = 0;
    // Speech bubbles need a real text renderer; drop the looks-extension
    // listener and record say/think ourselves.
    runtime.removeAllListeners('SAY');
    runtime.on('SAY', (target, type, message) => {
        if (message === '' || message === null || message === undefined) return;
        const entry = {frame, sprite: target.getName(), type, message: String(message)};
        says.push(entry);
        trace({event: 'say', ...entry});
    });
    runtime.on('QUESTION', question => {
        if (question === null) return;
        trace({event: 'ask', frame, question});
        // Answer on the next tick, like a user typing instantly.
        setImmediate(() => vm.runtime.emit('ANSWER', opts.answer));
    });

    vm.setCompilerOptions({enabled: opts.compiler, warpTimer: true});
    vm.setFramerate(opts.fps);
    vm.setTurboMode(false);

    try {
        await vm.loadProject(fs.readFileSync(opts.file));
    } catch (e) {
        fail(`Failed to load project: ${e && e.message || e}`);
    }

    // Text to Speech needs the online synthesis service: stub it. Each speak
    // block is recorded and waits a deterministic virtual duration instead.
    const speech = [];
    const pendingSpeech = [];
    if (runtime._primitives.text2speech_speakAndWait) {
        runtime._primitives.text2speech_speakAndWait = (args, util) => {
            const text = String(args.WORDS).substring(0, 128);
            const ext = runtime.ext_text2speech;
            const state = ext && ext._getState ? ext._getState(util.target) : {};
            const entry = {frame, sprite: util.target.getName(), text, voice: state.voiceId,
                language: ext && ext.getCurrentLanguage ? ext.getCurrentLanguage() : undefined};
            speech.push(entry);
            trace({event: 'speak', ...entry});
            return new Promise(resolve => pendingSpeech.push({until: simulatedMs + 300 + 55 * text.length, resolve}));
        };
    }

    // Attach the fake renderer after load so costume decoding (which needs a
    // real canvas) is skipped, but pen + clones still have a renderer.
    // Only rasterize when an image was asked for; otherwise just count pen ops.
    const canvas = new PenCanvas(480, 360, Boolean(opts.png));
    runtime.attachRenderer(makeFakeRenderer(canvas));

    // Virtual clock: every frame advances exactly 1000/fps ms.
    const frameMs = 1000 / opts.fps;
    let simulatedMs = 0;
    // The project timer, `wait`, and glides all read runtime.currentMSecs.
    // The VM refreshes it from Date.now() each tick, so pin it to virtual time.
    runtime.updateCurrentMSecs = () => { runtime.currentMSecs = simulatedMs; };
    runtime.currentMSecs = 0;
    const realNow = Date.now;

    const keyboard = runtime.ioDevices.keyboard;
    const mouse = runtime.ioDevices.mouse;

    const wallStart = realNow();
    reseedRandom();
    vm.greenFlag();

    let idle = false;
    const writePng = (file) => fs.writeFileSync(file, canvas.toPNG());

    for (frame = 0; frame < opts.frames; frame++) {
        for (const ev of opts.keys) {
            if (ev.frame !== frame) continue;
            const [key, action] = ev.args;
            if (action === 'down' || action === 'tap') keyboard.postData({key: normalizeKey(key), isDown: true});
            if (action === 'up') keyboard.postData({key: normalizeKey(key), isDown: false});
        }
        for (const ev of opts.keys) {
            // "tap" releases one frame later
            if (ev.frame + 1 === frame && ev.args[1] === 'tap') keyboard.postData({key: normalizeKey(ev.args[0]), isDown: false});
        }
        for (const ev of opts.mouse) {
            if (ev.frame !== frame) continue;
            const [x, y, action] = ev.args;
            const cx = parseFloat(x) + 240, cy = 180 - parseFloat(y);
            mouse.postData({x: cx, y: cy, canvasWidth: 480, canvasHeight: 360,
                isDown: action === 'down' ? true : action === 'up' ? false : undefined});
        }

        for (let i = pendingSpeech.length - 1; i >= 0; i--) {
            if (pendingSpeech[i].until <= simulatedMs) {
                pendingSpeech[i].resolve();
                pendingSpeech.splice(i, 1);
            }
        }
        runtime.currentMSecs = simulatedMs;
        runtime._step();
        simulatedMs += frameMs;

        if (opts.pngEvery && opts.png && frame % opts.pngEvery === 0) {
            writePng(opts.png.replace(/\.png$/i, `-${String(frame).padStart(5, '0')}.png`));
        }

        const running = runtime.threads.filter(t => !t.isKilled && t.status !== 4 /* STATUS_DONE */);
        if (opts.untilIdle && running.length === 0 && frame > 0) {
            idle = true;
            frame++;
            break;
        }
        if (realNow() - wallStart > opts.maxWallMs) {
            errors.push(`Aborted after ${opts.maxWallMs}ms of real time (frame ${frame}).`);
            frame++;
            break;
        }
        // Let promise-based blocks (ask/answer, asset loads) resolve between frames.
        if (frame % 4 === 0) await new Promise(r => setImmediate(r));
    }

    const result = {
        ok: errors.length === 0,
        frames: frame,
        simulatedMs: Math.round(simulatedMs),
        wallMs: realNow() - wallStart,
        idle,
        compiler: opts.compiler,
        says,
        speech,
        errors,
        targets: snapshotTargets(vm, opts.fullLists),
        pen: {...canvas.stats}
    };
    if (opts.png) {
        writePng(opts.png);
        result.pen.png = path.resolve(opts.png);
    }
    emit(result);
    vm.stopAll();
    process.exit(0);
}

function normalizeKey (key) {
    const k = key.toLowerCase();
    const map = {left: 'ArrowLeft', right: 'ArrowRight', up: 'ArrowUp', down: 'ArrowDown', space: ' ', enter: 'Enter'};
    return map[k] || key;
}

main().catch(e => fail(`Harness crashed: ${e && e.stack || e}`));
