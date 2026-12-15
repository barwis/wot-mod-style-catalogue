/**
 * Style Catalogue - the hexagon in the garage.
 *
 * It sits beside the game's crew, vehicle and customization buttons and
 * opens the catalogue panel. The game's three open drop-up menus and carry
 * a small arrow; this one opens a panel, so it has no arrow.
 *
 * Every image comes from the game's own gui/maps/icons/hangar/vehicleMenu,
 * through img://, so the mod ships no art of its own.
 */
(function () {
    'use strict';

    var IS_GAMEFACE = (typeof engine !== 'undefined' && engine.isAttached);
    var ICON_BASE = IS_GAMEFACE ? 'img://gui/maps/icons/' : 'icons/';
    var MENU = 'hangar/vehicleMenu/';

    // The upscale set is the largest the game has; the browser scales it
    // down to whatever size the garage is using, so it stays crisp.
    var ART = {
        normal: MENU + 'upscale/btn_enabled.png',
        hover: MENU + 'upscale/btn_enabled_hover.png',
        opened: MENU + 'upscale/btn_enabled_opened.png',
        disabled: MENU + 'upscale/btn_disabled.png',
        icon: MENU + 'upscale/quickTraining.png'
    };

    /**
     * The game's three glyphs are drawn to fill a hexagon; the book is a
     * menu-item icon, drawn for a list row, so in the same box it comes out
     * far smaller. Its box is enlarged until it carries the same weight.
     *
     * The icon box is 56 of the plate's 96, which the game draws at 70 by
     * 70 pixels. Measured on screen in that box, the game's glyphs stand
     * 33x45, 26x44 and 19x33 - diagonals of 56, 51 and 38. The book is
     * 56x38 inside its 128 pixel icon, so unscaled it would be 31x21, a
     * diagonal of 37: smaller than any of them. At 1.45 it is 44x30, a
     * diagonal of 54, between the vehicle glyph and the crew glyph.
     */
    var ICON_SCALE = 1.45;

    var lastRaw = null;
    var hexEl = null;
    var isHover = false;
    var isOpen = false;
    var isDisabled = false;

    // Wulf scalar properties can arrive as { value: ... } wrappers.
    function unwrap(value) {
        if (value && typeof value === 'object' && value.value !== undefined) {
            return value.value;
        }
        return value;
    }

    function byId(id) {
        return document.getElementById(id);
    }

    function bg(el, path) {
        el.style.backgroundImage = 'url("' + ICON_BASE + path + '")';
    }

    function resize(w, h) {
        // One rem is one pixel of the design, scaled, the same as the
        // panel: this page's stylesheet is written in rem so that its text
        // grows with its box instead of staying 13 pixels tall on a big
        // screen. The renderer usually sets this; it is set here too so the
        // page does not depend on that.
        try {
            var s = (typeof viewEnv !== 'undefined' && viewEnv.getScale)
                ? viewEnv.getScale() : 0;
            document.documentElement.style.fontSize = ((s > 0 ? s : 1)) + 'px';
        } catch (e) {}
        document.documentElement.style.width = w + 'px';
        document.documentElement.style.height = h + 'px';
        document.body.style.width = w + 'px';
        document.body.style.height = h + 'px';
        var root = byId('catalogue-button');
        if (root) {
            root.style.width = w + 'px';
            root.style.height = h + 'px';
        }
        if (typeof viewEnv !== 'undefined' && viewEnv.resizeViewPx) {
            viewEnv.resizeViewPx(w, h);
        }
    }

    /**
     * The game sends the hexagon's size in screen pixels, so the button
     * matches the garage's own at any resolution and interface scale.
     */
    function render(d) {
        var size = d.size || 120;
        var icon = Math.round(size * (56 / 96) * ICON_SCALE);
        // The window is the hexagon drawn in the plate art, not the art's
        // square canvas; the game sends both, and either can be worked out
        // from the other.
        var w = d.width || Math.round(size * 0.5333);
        var h = d.height || Math.round(size * 0.6);

        resize(w, h);

        hexEl.style.width = w + 'px';
        hexEl.style.height = h + 'px';

        // The art is the whole canvas, centred, so its hexagon fills the
        // window and its transparent margin falls outside.
        var plates = document.getElementsByClassName('hex-bg');
        for (var i = 0; i < plates.length; i++) {
            plates[i].style.width = size + 'px';
            plates[i].style.height = size + 'px';
            plates[i].style.left = Math.round((w - size) / 2) + 'px';
            plates[i].style.top = Math.round((h - size) / 2) + 'px';
        }

        var ic = byId('hex-icon');
        ic.style.width = icon + 'px';
        ic.style.height = icon + 'px';
        ic.style.marginLeft = (-icon / 2) + 'px';
        ic.style.marginTop = (-icon / 2) + 'px';

        isDisabled = !!d.disabled;
        if (isDisabled) isHover = false;
        setOpen(!!d.open);
    }

    function setOpen(open) {
        isOpen = open;
        paint();
    }

    function paint() {
        var cls = '';
        if (isDisabled) cls = 'is-disabled';
        else if (isOpen) cls = 'is-open';
        else if (isHover) cls = 'is-hover';
        hexEl.className = cls;
    }

    /**
     * The explanation is the game's own tooltip window, opened from Python:
     * the page only says when the mouse arrives and where it is, so the
     * tooltip can be put at the pointer the way the game puts its own.
     */
    function onEnter(e) {
        // The game's hexagons neither light up nor explain themselves while
        // they are unavailable, so neither does this one: no plate change,
        // and no onHover, which is what opens the tooltip.
        if (isDisabled) return;
        isHover = true;
        paint();
        callModel('onHover', {
            over: '1',
            x: String(Math.round(e && e.clientX || 0)),
            y: String(Math.round(e && e.clientY || 0))
        });
    }

    // Leaving is never swallowed, even while unavailable: a tooltip opened
    // a moment before the hexagon went grey is still Python's to close.
    function onLeave() {
        isHover = false;
        paint();
        callModel('onHover', { over: '0', x: '0', y: '0' });
    }

    function onClick() {
        if (isDisabled) return;
        onLeave();
        callModel('onClick');
    }

    function callModel(name, arg) {
        if (!IS_GAMEFACE) return;
        try {
            var m = window.model;
            if (!m || typeof m[name] !== 'function') return;
            if (arg === undefined) m[name](); else m[name](arg);
        } catch (e) {
            // Nothing to show it in: the button simply does not react.
        }
    }

    function readModel() {
        try {
            var raw = String(unwrap(window.model.payload) || '{}');
            if (raw === lastRaw) return;
            lastRaw = raw;
            render(JSON.parse(raw));
        } catch (e) {
            // The button stays as it was.
        }
    }

    function hook() {
        readModel();
        engine.on('viewEnv.onDataChanged', readModel);
        viewEnv.addDataChangedCallback('model', 0, true);
    }

    function init() {
        hexEl = byId('hex');

        bg(byId('bg-normal'), ART.normal);
        bg(byId('bg-hover'), ART.hover);
        bg(byId('bg-opened'), ART.opened);
        bg(byId('bg-disabled'), ART.disabled);
        bg(byId('hex-icon'), ART.icon);

        hexEl.addEventListener('mouseenter', onEnter);
        hexEl.addEventListener('mouseleave', onLeave);
        hexEl.addEventListener('click', onClick);

        if (!IS_GAMEFACE) return;
        var start = function () {
            requestAnimationFrame(function () {
                requestAnimationFrame(hook);
            });
        };
        if (engine.whenReady && engine.whenReady.then) {
            engine.whenReady.then(start);
        } else {
            start();
        }
    }

    // For the browser test page.
    window.CatalogueButton = { render: render, setOpen: setOpen };

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
