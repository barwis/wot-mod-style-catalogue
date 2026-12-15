/**
 * Style Catalogue - the tank's heading over the game's preview screen.
 * It shows what the game sends in the view model's "payload": tier, class,
 * name and experience of the tank the style is previewed on.
 */
(function () {
    'use strict';

    var IS_GAMEFACE = (typeof engine !== 'undefined' && engine.isAttached);
    // Every icon is a file from the game's own gui/maps/icons.
    var ICON_BASE = IS_GAMEFACE ? 'img://gui/maps/icons/' : 'icons/';
    // The game's names for a class's icon files, and for a role's.
    var CLASSES = {
        lightTank: 'light_tank', mediumTank: 'medium_tank', heavyTank: 'heavy_tank',
        'AT-SPG': 'tank_destroyer', SPG: 'spg'
    };
    var ROLES = {
        assault: 'assault', 'break': 'break', universal: 'universal', support: 'support',
        sniper: 'sniper', scout: 'scout', wheeled: 'scout'
    };
    var lastRaw = null;
    var tipTarget = null;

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

    function resize(w, h) {
        var root = byId('tank-heading');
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
        root.style.width = w + 'px';
        root.style.height = h + 'px';
        document.documentElement.style.width = w + 'px';
        document.documentElement.style.height = h + 'px';
        document.body.style.width = w + 'px';
        document.body.style.height = h + 'px';
        if (typeof viewEnv !== 'undefined' && viewEnv.resizeViewPx) {
            viewEnv.resizeViewPx(w, h);
        }
    }

    function icon(el, path) {
        el.style.backgroundImage = 'url("' + ICON_BASE + path + '")';
    }

    function render(d) {
        if (d.width && d.height) resize(d.width, d.height);
        // The garage draws a smaller heading on screens under 2560x1440.
        var px = d.compact ? { type: 'x48x48', role: 'x16x16' } : { type: 'x64x64', role: 'x24x24' };
        byId('tank-heading').className = d.compact ? 'compact' : '';
        byId('heading-tier').textContent = d.tier || '';
        byId('heading-name').textContent = d.name || '';

        // The class icon, in a laurel wreath on an elite tank.
        var classEl = byId('heading-class');
        if (d.type && CLASSES[d.type]) {
            classEl.style.display = '';
            classEl.className = 'heading-class' + (d.elite ? ' elite' : '');
            icon(classEl, 'ui_kit/vehicle_type/' + px.type + '/' + (d.elite ? 'premium_' : '') +
                CLASSES[d.type] + '_' + px.type + '.png');
            setTip(classEl, d.typeName);
        } else {
            classEl.style.display = 'none';
        }

        // The role's icon follows the name; not every vehicle has a role.
        var roleEl = byId('heading-role');
        var role = ROLES[String(d.role || '').split('_').pop()];
        if (role) {
            roleEl.style.display = '';
            icon(roleEl, 'vehicleRoles/' + px.role + '/' + role + '.png');
            setTip(roleEl, d.roleName);
        } else {
            roleEl.style.display = 'none';
        }

        // Experience is only known for a tank the player owns.
        var hasXp = d.xp !== undefined && d.xp !== null && d.xp !== '';
        byId('heading-xp-row').style.display = hasXp ? '' : 'none';
        byId('heading-xp').textContent = hasXp ? d.xp : '';
        icon(byId('heading-xp-icon'), 'library/currency/' + (d.elite ? 'eliteXp' : 'tankXP') + '_16x16.png');
    }

    // -- Hover bubbles: every icon explains itself --
    function setTip(el, text) {
        if (text) el.setAttribute('data-tip', text); else el.removeAttribute('data-tip');
    }

    function onOver(e) {
        var node = e.target;
        while (node && node !== document) {
            if (node.getAttribute && node.getAttribute('data-tip')) {
                showTip(node);
                return;
            }
            node = node.parentNode;
        }
        hideTip();
    }

    function showTip(target) {
        var tip = byId('heading-tip');
        tipTarget = target;
        tip.textContent = target.getAttribute('data-tip');
        tip.style.opacity = '0';
        tip.style.display = 'block';
        // The bubble's size is only known a frame or two after its text
        // changes, so it is placed then and shown afterwards.
        requestAnimationFrame(function () {
            requestAnimationFrame(function () {
                if (tipTarget !== target) return;
                var root = byId('tank-heading').getBoundingClientRect();
                var r = target.getBoundingClientRect();
                var w = tip.offsetWidth;
                var left = r.left - root.left + r.width / 2 - w / 2;
                left = Math.max(2, Math.min(left, root.width - w - 2));
                tip.style.left = Math.round(left) + 'px';
                // Under an icon in the name row; above the one in the row below.
                var below = r.bottom - root.top + 2;
                tip.style.top = Math.round(below + tip.offsetHeight > root.height ? r.top - root.top - tip.offsetHeight - 2 : below) + 'px';
                tip.style.opacity = '1';
            });
        });
    }

    function hideTip() {
        tipTarget = null;
        byId('heading-tip').style.display = 'none';
    }

    function readModel() {
        try {
            var raw = String(unwrap(window.model.payload) || '{}');
            if (raw === lastRaw) return;
            lastRaw = raw;
            render(JSON.parse(raw));
        } catch (e) {
            // Nothing to show the error in: the heading just stays as it was.
        }
    }

    function hook() {
        readModel();
        engine.on('viewEnv.onDataChanged', readModel);
        viewEnv.addDataChangedCallback('model', 0, true);
    }

    function init() {
        var root = byId('tank-heading');
        root.addEventListener('mouseover', onOver);
        root.addEventListener('mouseleave', hideTip);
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
    window.TankHeading = { render: render };

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
