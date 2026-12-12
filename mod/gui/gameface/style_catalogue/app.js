/**
 * Style Catalogue - Gameface UI Controller
 * Runs in its own Wulf Window. Python controls show/hide via Window.show()/hide().
 */
(function () {
    'use strict';

    var IS_GAMEFACE = (typeof engine !== 'undefined' && engine.isAttached);

    var BASE_WIDTH = 560;
    var BASE_HEIGHT = 1080;

    // -- State --
    var allStyles = [];
    var dataVehicle = '';
    var bridgeError = '';
    var modelHooked = false;
    // 'list' or 'grid'. The cards are the same in both; only the layout
    // changes, in CSS.
    var viewMode = 'list';
    var lastCatalogueRaw = null;
    var filteredStyles = [];
    var selectedId = null;
    var activeFilter = 'owned';
    var searchQuery = '';
    var CHUNK = 40;
    var renderedCount = 0;
    // How many rows at the head of the list are made for the current tank.
    var specificCount = 0;
    var cardEls = {};
    var lastStateRaw = null;
    var detail = null;
    var lastDetailRaw = null;

    // -- DOM refs --
    var panelEl, listEl, searchEl, countEl, applyBtn;
    var viewBtns;
    // The list of offers that Buy opens for a style sold in several ways.
    var buyMenuEl;
    // Whether the Store's offers are in: [idle|loading|ready|error, why not].
    var storeStatus = ['idle', ''];
    // Which opening of the panel the last state came from.
    var lastOpened = null;
    var filterBtns;
    var tipEl = null;
    var mouseX = 0, mouseY = 0;
    var scrollEl = null, thumbEl = null, scrollGeom = null;
    var scrollDragging = false, scrollGrip = 0, scrollTarget = 0;
    var SCROLL_PAD = 8, SCROLL_MIN_THUMB = 32;
    var tipTarget = null;

    var panelHeight = 0;
    // The panel is not always the same width: a narrow screen gets a
    // narrower one, and two columns of pictures instead of three. Both
    // numbers come from the game, which knows the breakpoint.
    var panelWidth = 0;
    // Until the game says otherwise, the count that goes with BASE_WIDTH.
    var gridCols = 4;
    var gridTile = '';
    var panelPx = 0;
    var gridStyleEl = null;
    var GRID_GAP = 8;
    // What the right-hand edge gives up, so that the grid ends as far from
    // the panel's border as it starts from it and lines up with the search
    // box and the buttons above. It matches the header's padding, not the
    // scrollbar: the scrollbar's thumb is drawn 8 to 12px in from the
    // border and stays clear of a tile that stops at 16.
    //
    // The renderer also keeps part of the row back for a scrollbar it never
    // draws -- that is why the tiles are measured in pixels and not in
    // percentages -- and this margin has to cover that reserve as well, or
    // the last column wraps to a row of its own. The reserve was put at
    // about 15px when the percentages failed, so 16 is the smallest honest
    // figure here; if a column ever drops, this is the number to raise.
    var SCROLL_MARGIN = 16;

    function applyScale() {
        var scale = 1;
        if (IS_GAMEFACE) {
            try {
                if (typeof viewEnv !== 'undefined' && viewEnv.getScale) {
                    scale = viewEnv.getScale();
                    if (!scale || scale <= 0) scale = 1;
                }
            } catch (e) {}
        }
        // The game says how wide the panel is and how tall it may be: it
        // has to stay between the lobby's top and bottom bars, and it is
        // narrower on a screen that cannot spare the width.
        var w = panelWidth || Math.round(BASE_WIDTH * scale);
        var h = panelHeight || Math.round(BASE_HEIGHT * scale);
        panelPx = w;
        if (IS_GAMEFACE) try {
            var panel = document.getElementById('style-catalogue');
            if (panel) {
                panel.style.width = w + 'px';
                panel.style.height = h + 'px';
            }
            document.documentElement.style.width = w + 'px';
            document.documentElement.style.height = h + 'px';
            document.body.style.width = w + 'px';
            document.body.style.height = h + 'px';
            if (typeof viewEnv !== 'undefined' && viewEnv.resizeViewPx) {
                viewEnv.resizeViewPx(w, h);
            }
        } catch (e) {}
        applyGrid();
        updateScrollbarSoon();
    }

    /* The tiles are sized here rather than in the stylesheet, because the
       panel's width is not fixed: it follows the screen's breakpoint, and
       so does the number of columns. One sum covers every width.

       The list's box, less its own left padding and the margin at the right
       edge, is what the row has to spend; the tiles divide what is left of
       it once the gaps between them are taken out. At the width this was
       drawn for it comes to the same 168px tile in a 520px row that the
       stylesheet used to name outright. */
    function applyGrid() {
        // Worked out from the width the panel is being given, never read
        // back off the page. The renderer does not lay the panel out again
        // before this runs, so a measurement here is the width the panel
        // had a moment ago: that is what put a 255px tile in a 420px panel
        // when the screen changed shape. The panel's own border is the
        // only thing between its width and the list's.
        var span = (panelPx || BASE_WIDTH) - 2 - 16 - SCROLL_MARGIN;
        if (span < 120) return;
        var cols = gridCols > 2 ? gridCols : 2;
        var tile = Math.floor((span - (cols - 1) * GRID_GAP) / cols);
        // A tile this small is not a picture any more; drop a column first.
        while (cols > 2 && tile < 90) {
            cols -= 1;
            tile = Math.floor((span - (cols - 1) * GRID_GAP) / cols);
        }
        if (tile < 60) return;
        // The division leaves pixels over -- four tiles of 125 and three
        // gaps of 8 come to 524 of the 526 there are -- and those pixels
        // showed up as a row of tiles ending two short of the buttons above
        // it. They are spent on the gaps instead: shrink the tile a pixel
        // at a time until what is left over divides evenly between them.
        // Four steps at the most, and the gap only ever grows, so the tiles
        // still end exactly on the span.
        var gap = GRID_GAP;
        if (cols > 1) {
            for (var step = 0; step < cols; step++) {
                var slack = span - cols * tile;
                if (slack % (cols - 1) === 0) {
                    gap = slack / (cols - 1);
                    break;
                }
                tile -= 1;
            }
        }
        if (tile + 'x' + cols + 'x' + gap === gridTile) return;
        gridTile = tile + 'x' + cols + 'x' + gap;
        // Three columns or more make a 4:3 tile. Two is only ever reached
        // by the loop above, on a panel too narrow for the count the game
        // asked for, and there the tile goes 16:9 instead: two columns of
        // 4:3 would be 140px tall apiece and save about 4px of scrolling a
        // style over the plain list, which is no reason to leave it. The
        // wider crop costs nothing: the pictures are wider than they are
        // tall to begin with, and the list view crops them harder still.
        var high = Math.round(tile * (cols >= 3 ? 0.75 : 0.5625));
        if (gridStyleEl === null) {
            gridStyleEl = document.createElement('style');
            var head = document.getElementsByTagName('head')[0] || document.body;
            head.appendChild(gridStyleEl);
        }
        gridStyleEl.textContent =
            '#style-catalogue.view-grid .style-card{' +
            'flex-basis:' + tile + 'px;width:' + tile + 'px;' +
            'min-width:' + tile + 'px;max-width:' + tile + 'px;' +
            'height:' + high + 'px}' +
            '#style-catalogue.view-grid .list-section,' +
            '#style-catalogue.view-grid .store-note,' +
            '#style-catalogue.view-grid .empty-state{' +
            'flex-basis:' + span + 'px;width:' + span + 'px;min-width:' + span + 'px}' +
            '#style-catalogue.view-grid .styles-list{gap:' + gap + 'px}';
    }

    // Wulf scalar properties can arrive as { value: ... } wrappers.
    function unwrap(value) {
        if (value && typeof value === 'object' && value.value !== undefined) {
            return value.value;
        }
        return value;
    }

    function setBridgeError(msg) {
        bridgeError = msg;
        if (countEl) countEl.textContent = countText();
    }

    // The catalogue arrives through the model like everything else, so the
    // page never reads a file. The client indexes res_mods once at startup,
    // which made a file the mod writes during its own first run unreadable
    // until the next one.
    function applyModelCatalogue() {
        var data;
        try {
            var raw = String(unwrap(window.model.catalogue) || '');
            if (!raw || raw === lastCatalogueRaw) return;
            data = JSON.parse(raw);
            lastCatalogueRaw = raw;
        } catch (e) {
            setBridgeError('catalogue read failed: ' + e);
            return;
        }
        receiveData(data);
    }

    function applyModelState() {
        var state;
        try {
            var raw = String(unwrap(window.model.payload) || '{}');
            if (raw === lastStateRaw) return;
            state = JSON.parse(raw);
            lastStateRaw = raw;
        } catch (e) {
            setBridgeError('state read failed: ' + e);
            return;
        }
        applyState(state);
    }

    function applyModelDetail() {
        var d;
        try {
            var raw = String(unwrap(window.model.detail) || '{}');
            if (raw === lastDetailRaw) return;
            d = JSON.parse(raw);
            lastDetailRaw = raw;
        } catch (e) {
            setBridgeError('detail read failed: ' + e);
            return;
        }
        applyDetail(d);
    }

    function onModelChanged() {
        // The catalogue first: the state that follows is an overlay on it.
        applyModelCatalogue();
        applyModelState();
        applyModelDetail();
    }

    // The list only marks which style is on the game's preview screen; its
    // details are drawn by the separate detail view beside the description.
    function applyDetail(d) {
        var prevId = detail ? detail.id : null;
        detail = (d && d.id) ? d : null;
        if (prevId !== null && cardEls[prevId]) cardEls[prevId].classList.remove('previewing');
        updateApply();
        if (!detail && selectedId !== null) {
            // Nothing is on the preview screen any more (the mod view was
            // closed): the next opening starts with no card selected.
            if (cardEls[selectedId]) cardEls[selectedId].classList.remove('selected');
            selectedId = null;
        }
        if (!(detail && detail.preview)) return;
        var card = cardEls[detail.id];
        if (card) card.classList.add('previewing');
        // A preview the mod opened by itself (when the panel opens) selects
        // its card too, and brings it into view.
        if (selectedId !== detail.id) {
            if (selectedId !== null && cardEls[selectedId]) cardEls[selectedId].classList.remove('selected');
            selectedId = detail.id;
            if (card) {
                card.classList.add('selected');
                var top = card.getBoundingClientRect().top - listEl.getBoundingClientRect().top + listEl.scrollTop;
                if (top < listEl.scrollTop || top + card.offsetHeight > listEl.scrollTop + listEl.clientHeight) {
                    listEl.scrollTop = Math.max(0, top - 8);
                }
            }
        }
    }

    function applyState(state) {
        if (!state || !state.incompatible) return;
        if ((state.height && state.height !== panelHeight) ||
            (state.width && state.width !== panelWidth) ||
            (state.columns && state.columns !== gridCols)) {
            if (state.height) panelHeight = state.height;
            if (state.width) panelWidth = state.width;
            if (state.columns) gridCols = state.columns;
            gridTile = '';
            applyScale();
        }
        var vehicle = state.vehicle || '';
        if (vehicle !== dataVehicle) selectedId = null;
        dataVehicle = vehicle;
        var blocked = {};
        for (var i = 0; i < state.incompatible.length; i++) {
            blocked[state.incompatible[i]] = true;
        }
        var specific = {};
        var specificIds = state.specific || [];
        for (var k = 0; k < specificIds.length; k++) {
            specific[specificIds[k]] = true;
        }
        var rentedIds = state.rented || [];
        var rented = {};
        for (var r = 0; r < rentedIds.length; r++) {
            rented[rentedIds[r]] = true;
        }
        var owned = state.owned || {};
        // On sale and not owned: a list of offers for each style.
        var shop = state.shop || {};
        storeStatus = state.store || ['idle', ''];
        // Every opening of the panel starts on the Owned tab.
        if (state.opened !== undefined && state.opened !== lastOpened) {
            if (lastOpened !== null) setFilter('owned');
            lastOpened = state.opened;
        }
        for (var j = 0; j < allStyles.length; j++) {
            var s = allStyles[j];
            s.offers = (shop[s.id] || []).map(toOffer);
            s.in_shop = s.offers.length > 0;
            s.is_applied = s.id === state.applied;
            s.is_for_current_vehicle = !blocked[s.id];
            s.is_specific = !!specific[s.id];
            s.owned_count = owned[s.id] || 0;
            s.is_owned = s.owned_count > 0;
            s.is_rented = !!rented[s.id];
        }
        applyFilters();
    }

    function hookModel() {
        if (modelHooked) return;
        modelHooked = true;
        try {
            onModelChanged();
            engine.on('viewEnv.onDataChanged', onModelChanged);
            viewEnv.addDataChangedCallback('model', 0, true);
        } catch (e) {
            setBridgeError('model hook failed: ' + e);
        }
    }

    function callModel(name, arg) {
        try {
            var m = window.model;
            if (!m || typeof m[name] !== 'function') {
                setBridgeError('model.' + name + ' unavailable');
                return;
            }
            if (arg === undefined) m[name](); else m[name](arg);
        } catch (e) {
            setBridgeError(name + ' failed: ' + e);
        }
    }

    function init() {
        panelEl = document.getElementById('style-catalogue');
        listEl = document.getElementById('styles-list');
        searchEl = document.getElementById('search');
        countEl = document.getElementById('style-count');
        filterBtns = document.querySelectorAll('#style-catalogue .category-filters .filter-btn');
        viewBtns = document.querySelectorAll('#style-catalogue .view-filters .filter-btn');

        var closeBtn = document.getElementById('btn-close');
        if (closeBtn) {
            closeBtn.innerHTML = ICON_CLOSE;
            closeBtn.addEventListener('click', onClose);
        }

        tipEl = document.createElement('div');
        tipEl.className = 'tip';
        panelEl.appendChild(tipEl);
        panelEl.addEventListener('mouseover', onTipOver);
        panelEl.addEventListener('mousemove', onTipMove);
        panelEl.addEventListener('mouseleave', hideTip);
        listEl.addEventListener('scroll', hideTip);

        scrollEl = document.createElement('div');
        scrollEl.className = 'list-scroll';
        scrollEl.innerHTML = '<div class="list-scroll-track"></div><div class="list-scroll-thumb"></div>';
        panelEl.appendChild(scrollEl);
        thumbEl = scrollEl.lastChild;
        scrollEl.addEventListener('mousedown', onScrollbarDown);
        document.addEventListener('mousemove', onScrollbarMove);
        document.addEventListener('mouseup', endScrollbarDrag);
        panelEl.addEventListener('mouseleave', endScrollbarDrag);
        panelEl.addEventListener('mouseenter', updateScrollbar);
        listEl.addEventListener('scroll', updateScrollbar);

        searchEl.addEventListener('input', onSearch);
        searchEl.addEventListener('input', function () {
            var lbl = document.getElementById('search-label');
            if (lbl) lbl.style.display = searchEl.value ? 'none' : '';
        });
        applyBtn = document.getElementById('btn-apply');
        applyBtn.addEventListener('click', onApply);
        buyMenuEl = document.getElementById('buy-menu');
        if (buyMenuEl) {
            buyMenuEl.addEventListener('click', onBuyMenuClick);
            document.addEventListener('mousedown', onBuyMenuOutside);
        }
        updateApply();

        for (var i = 0; i < filterBtns.length; i++) {
            filterBtns[i].addEventListener('click', onFilterClick);
        }
        for (var v = 0; v < viewBtns.length; v++) {
            viewBtns[v].addEventListener('click', onViewClick);
        }

        listEl.addEventListener('click', onListClick);
        listEl.addEventListener('scroll', appendIfNearEnd);

        if (IS_GAMEFACE) {
            var afterLayout = function () {
                requestAnimationFrame(function () {
                    requestAnimationFrame(function () {
                        applyScale();
                        hookModel();
                    });
                });
            };
            if (engine.whenReady && engine.whenReady.then) {
                engine.whenReady.then(afterLayout);
            } else {
                afterLayout();
            }
            if (typeof viewEnv !== 'undefined' && viewEnv.onScaleUpdated) {
                viewEnv.onScaleUpdated.add(applyScale);
            }
        } else if (hasInlineData()) {
            receiveData(window.__STYLES_DATA__);
        } else {
            loadPlaceholderData();
        }
    }

    // -- Data --
    // Only the browser preview uses this: open index.html outside the game
    // and window.__STYLES_DATA__ can stand in for the model.
    function hasInlineData() {
        var d = window.__STYLES_DATA__;
        return !!(d && d.styles && d.styles.length > 0);
    }

    function receiveData(data) {
        allStyles = data.styles || [];
        applyFilters();
    }

    function loadPlaceholderData() {
        receiveData({
            styles: [
                { id: 1, name: 'Dazzle', description: 'Bold geometric pattern.', icon: '', season: 'All', is_historical: true, is_fictional: false, is_owned: true, is_applied: false, is_3d: false, is_progressive: false, is_editable: true, is_for_current_vehicle: true, vehicles: [], vehicle_count: 0, owned_count: 2, in_shop: false, is_rented: false },
                { id: 2, name: 'Iron Wolf', description: 'Metallic 3D style.', icon: '', season: 'All', is_historical: false, is_fictional: true, is_owned: false, is_applied: false, is_3d: true, is_progressive: false, is_editable: false, is_for_current_vehicle: true, vehicles: ['Obj. 140'], vehicle_count: 1, owned_count: 0, in_shop: false, is_rented: false },
            ]
        });
    }

    // -- Filtering --
    // [currency, price, price before a discount, affordable, rental battles,
    //  items in a bundle, where: x the customization screen, s the Store]
    function toOffer(o) {
        return { cur: o[0], price: o[1], full: o[2] || 0, affordable: o[3] !== 0,
                 rent: o[4] || 0, bundle: o[5] || 0, where: o[6] || 'x' };
    }

    function applyFilters() {
        var fuzzyIds = {};
        filteredStyles = allStyles.filter(function (s) {
            // Styles that cannot go on the current tank are left out.
            if (!s.is_for_current_vehicle) return false;
            if (searchQuery) {
                var name = s.name.toLowerCase();
                if (name.indexOf(searchQuery) === -1 &&
                    s.description.toLowerCase().indexOf(searchQuery) === -1) {
                    if (!fuzzyContains(name, searchQuery)) return false;
                    fuzzyIds[s.id] = true;
                }
            }
            if (activeFilter === 'owned' && !s.is_owned) return false;
            if (activeFilter === 'shop' && !s.in_shop) return false;
            return true;
        });
        // Styles made for this very tank come first (the applied one at
        // their head), then the applied style, the rest, and near-matches.
        var own = [], applied = [], exact = [], fuzzy = [];
        for (var i = 0; i < filteredStyles.length; i++) {
            var f = filteredStyles[i];
            if (fuzzyIds[f.id]) fuzzy.push(f);
            else if (f.is_specific) { if (f.is_applied) own.unshift(f); else own.push(f); }
            else if (f.is_applied) applied.push(f);
            else exact.push(f);
        }
        filteredStyles = own.concat(applied, exact, fuzzy);
        specificCount = own.length;
        render();
        // The tab decides what the footer button is for.
        updateApply();
    }

    // Typo-tolerant "contains": true when some part of text is within a few
    // edits (insert, delete, replace, swap of neighbours) of the query.
    function fuzzyContains(text, query) {
        var m = query.length;
        var maxErr = m < 4 ? 0 : m < 8 ? 1 : 2;
        if (maxErr === 0) return false;
        var prev2 = null, prev = [], cur, i, j;
        for (i = 0; i <= m; i++) prev[i] = i;
        for (j = 1; j <= text.length; j++) {
            cur = [0];
            for (i = 1; i <= m; i++) {
                var v = Math.min(
                    prev[i - 1] + (query.charAt(i - 1) === text.charAt(j - 1) ? 0 : 1),
                    prev[i] + 1,
                    cur[i - 1] + 1);
                if (i > 1 && j > 1 && query.charAt(i - 1) === text.charAt(j - 2) &&
                        query.charAt(i - 2) === text.charAt(j - 1)) {
                    v = Math.min(v, prev2[i - 2] + 1);
                }
                cur[i] = v;
            }
            if (cur[m] <= maxErr) return true;
            prev2 = prev;
            prev = cur;
        }
        return false;
    }

    function emptyReason() {
        if (allStyles.length === 0) return 'No style data loaded';
        if (activeFilter === 'shop') return 'Nothing on sale for this tank that you do not already own';
        return searchQuery ? 'No styles match this search' : 'You own no styles that fit this tank';
    }

    function countText() {
        // Listed styles (they fit the tank, the tab and the search) out of
        // every style in the game.
        var text = filteredStyles.length + ' of ' + allStyles.length + ' styles';
        if (dataVehicle) text = dataVehicle + ': ' + text;
        return bridgeError ? text + ' [' + bridgeError + ']' : text;
    }

    // -- Icons: every one is a file from the game's own gui/maps/icons --
    var ICON_BASE = IS_GAMEFACE ? 'img://gui/maps/icons/' : 'icons/';

    function icon(path, w, h, cls) {
        return '<img class="' + cls + '" src="' + ICON_BASE + path + '" width="' + w + '" height="' + h + '">';
    }

    var ICON_APPLIED = icon('customization/equipped_slot.png', 80, 80, 'applied-marker');
    var ICON_NON_HIST = icon('customization/non_historical_mini.png', 21, 18, 'icon-warning');
    var ICON_FICTIONAL = icon('customization/fantastical_mini.png', 21, 18, 'icon-warning');
    var ICON_EDITABLE = icon('customization/editable_small.png', 16, 16, 'icon-editable');
    var ICON_GARAGE = icon('customization/storage_icon.png', 20, 16, 'icon-garage');
    var ICON_GOLD = icon('library/GoldIcon-2.png', 16, 16, 'icon-currency');
    var ICON_CREDITS = icon('library/CreditsIcon-2.png', 16, 16, 'icon-currency');
    var ICON_BONDS = icon('library/CrystalIcon-2.png', 16, 16, 'icon-currency');
    var ICON_LIMIT_SEP = icon('customization/tooltip_separator.png', 3, 21, 'limit-sep');
    var ICON_PREMIUM = icon('library/prem_small_icon.png', 20, 17, 'icon-limit');
    // name, card class, icon
    var CURRENCIES = {
        g: ['gold', 'price-gold', ICON_GOLD],
        c: ['credits', 'price-credits', ICON_CREDITS],
        b: ['bonds', 'price-bonds', ICON_BONDS]
    };
    var CURRENCY_ICONS = { gold: ICON_GOLD, credits: ICON_CREDITS, bonds: ICON_BONDS };

    // Prices of a style on sale: one for each place that sells it.
    function priceHtml(offers) {
        var html = '<div class="style-price">';
        for (var i = 0; i < offers.length && i < 3; i++) {
            var o = offers[i];
            var cur = CURRENCIES[o.cur] || CURRENCIES.g;
            // Red when the player cannot pay it, as the game shows prices.
            html += '<span class="price-chip ' + cur[1] + (o.affordable ? '' : ' price-short') +
                '" data-tip="' + esc(offerTip(o, cur[0])) + '">' +
                (o.full ? '<span class="price-full">' + formatPrice(o.full) + '</span>' : '') +
                formatPrice(o.price) + ' ' + cur[2] +
                (o.bundle ? '<span class="price-bundle">bundle</span>' : '') + '</span>';
        }
        return html + '</div>';
    }

    function offerTip(o, name) {
        var tip;
        if (o.where === 'x') {
            tip = (o.rent ? 'Price for ' + o.rent + ' battles, in ' + name : 'Price in ' + name) +
                ', on the customization screen';
        } else {
            var place = o.cur === 'b' ? 'the bond store' : 'the Store';
            tip = o.bundle
                ? 'Price in ' + name + ' of a bundle of ' + o.bundle + ' items with this style, in ' + place
                : 'Price in ' + name + ', in ' + place;
            if (o.full) tip += ' (' + formatPrice(o.full) + ' before the discount)';
        }
        if (!o.affordable) tip += ' - you do not have enough';
        return tip;
    }

    // Nations, classes and tiers a style is limited to, drawn with the
    // icons of the game's own style tooltip ("Suitable for Vehicles").
    function limitsHtml(groups) {
        if (typeof groups === 'string') return esc(groups);
        var parts = [];
        for (var i = 0; i < groups.length; i++) {
            var g = groups[i], k;
            if (g.n) {
                var flags = '';
                for (k = 0; k < g.n.length; k++) {
                    flags += '<span class="limit-icon" data-tip="' + esc(g.n[k][1]) + '">' +
                        icon('filters/nations/' + g.n[k][0] + '.png', 26, 16, 'icon-limit') + '</span>';
                }
                parts.push(flags);
            }
            if (g.c || g.p) {
                var classes = '';
                for (k = 0; g.c && k < g.c.length; k++) {
                    classes += '<span class="limit-icon" data-tip="' + esc(g.c[k][1]) + '">' +
                        icon('filters/tanks/' + g.c[k][0] + '.png', 27, 17, 'icon-limit') + '</span>';
                }
                if (g.p) classes += '<span class="limit-icon" data-tip="Premium vehicles only">' + ICON_PREMIUM + '</span>';
                parts.push(classes);
            }
            if (g.l) parts.push('<span class="limit-tiers" data-tip="Vehicle tiers: ' + esc(g.l) + '">' + esc(g.l) + '</span>');
        }
        return parts.join(ICON_LIMIT_SEP);
    }

    // On the Shop tab: what is known about the Store's offers when they are
    // not in the list (yet).
    function storeNote() {
        if (activeFilter !== 'shop') return '';
        if (storeStatus[0] === 'loading') {
            return '<div class="store-note">Loading the Store\'s offers...</div>';
        }
        if (storeStatus[0] === 'error') {
            return '<div class="store-note store-error">The Store\'s offers could not be loaded: ' +
                esc(storeStatus[1] || 'no answer') +
                '. Only styles sold on the customization screen are listed. Opening the panel again retries.</div>';
        }
        return '';
    }
    var ICON_CLOSE = icon('library/close.png', 24, 24, 'icon-close');

    // -- Hover bubbles: any element with data-tip explains itself --
    function findTip(node) {
        while (node && node !== document) {
            if (node.getAttribute && node.getAttribute('data-tip')) return node;
            node = node.parentNode;
        }
        return null;
    }

    function onTipOver(e) {
        mouseX = e.clientX;
        mouseY = e.clientY;
        var target = findTip(e.target);
        if (target) showTip(target); else hideTip();
    }

    // A whole row is too big to hang a bubble under: its bubble follows
    // the pointer, as the game's own do.
    function followsPointer(target) {
        return target.classList && target.classList.contains('style-card');
    }

    function onTipMove(e) {
        mouseX = e.clientX;
        mouseY = e.clientY;
        if (tipTarget && followsPointer(tipTarget)) placeTip(tipTarget);
    }

    function showTip(target) {
        tipTarget = target;
        tipEl.textContent = target.getAttribute('data-tip');
        tipEl.style.opacity = '0';
        tipEl.style.display = 'block';
        // The bubble's size is only known a frame or two after its text
        // changes, so it is placed then and shown afterwards.
        placeTip(target);
        requestAnimationFrame(function () {
            requestAnimationFrame(function () {
                if (tipTarget !== target) return;
                placeTip(target);
                tipEl.style.opacity = '1';
            });
        });
    }

    function placeTip(target) {
        var panel = panelEl.getBoundingClientRect();
        var r = target.getBoundingClientRect();
        var w = tipEl.offsetWidth, h = tipEl.offsetHeight;
        var left, top;
        if (followsPointer(target)) {
            left = mouseX - panel.left + 14;
            top = mouseY - panel.top + 20;
            if (top + h > panel.height - 6) top = mouseY - panel.top - h - 10;
        } else {
            left = r.left - panel.left + r.width / 2 - w / 2;
            top = r.bottom - panel.top + 6;
            if (top + h > panel.height - 6) top = r.top - panel.top - h - 6;
        }
        left = Math.max(6, Math.min(left, panel.width - w - 6));
        tipEl.style.left = Math.round(left) + 'px';
        tipEl.style.top = Math.round(Math.max(6, top)) + 'px';
    }

    function hideTip() {
        tipTarget = null;
        if (tipEl) tipEl.style.display = 'none';
    }

    // -- Rendering --
    function sectionHtml(title, count, kind) {
        return '<div class="list-section ' + kind + '"><span class="list-section-title">' + esc(title) +
            '</span><span class="list-section-count">' + count + '</span></div>';
    }

    function cardHtml(s) {
        var classes = 'style-card';
        if (s.is_applied) classes += ' applied';
        if (s.id === selectedId) classes += ' selected';
        if (detail && detail.preview && detail.id === s.id) classes += ' previewing';
        if (!s.is_for_current_vehicle) classes += ' incompatible';
        if (s.is_specific) classes += ' specific';

        var html = '<div class="' + classes + '" data-id="' + s.id + '"' +
            (s.is_for_current_vehicle ? '' : ' data-tip="Does not fit the current vehicle"') + '>';

        var thumbStyle = '';
        if (s.icon) {
            thumbStyle = 'background-image:url(\'' + esc(s.icon) + '\')';
        } else {
            thumbStyle = 'background:' + getProceduralBg(s);
        }
        html += '<div class="card-thumb" style="' + thumbStyle + '"></div>';
        html += '<div class="card-overlay"></div>';
        if (s.is_3d) html += '<div class="thumb-tag" data-tip="3D style: changes the shape of the tank, not only its paint">3D</div>';
        if (s.is_specific) html += '<div class="specific-edge"></div>';

        if (s.is_applied) {
            html += ICON_APPLIED + '<div class="applied-hit" data-tip="Currently applied to this vehicle"></div>';
        }

        // The name stops short of the icons at the top right of the card.
        var iconsWidth = 14;
        html += '<div class="card-icons">';
        if (s.is_fictional) {
            html += '<span data-tip="Fantastical style">' + ICON_FICTIONAL + '</span>';
            iconsWidth += 24;
        } else if (!s.is_historical) {
            html += '<span data-tip="Non-historical style">' + ICON_NON_HIST + '</span>';
            iconsWidth += 24;
        }
        if (s.is_editable) {
            html += '<span data-tip="Adjustable: parts of this style can be changed">' + ICON_EDITABLE + '</span>';
            iconsWidth += 24;
        }
        if (s.is_owned && (s.owned_count || 0) > 0) {
            html += '<span class="owned-count" data-tip="You own ' + s.owned_count + ' of this style">' + ICON_GARAGE + s.owned_count + '</span>';
            iconsWidth += 36 + 7 * String(s.owned_count).length;
        }
        html += '</div>';

        html += '<div class="card-content">';
        html += '<div class="style-name" style="padding-right:' + iconsWidth + 'px">' + esc(s.name) + '</div>';

        // The icons at the top right say owned, applied, the kind of style
        // and adjustable; a pill is left only for what has no icon.
        var pills = '';
        // "All seasons" is the usual case and says nothing: only a style
        // limited to some map types names them.
        var season = String(s.season || '');
        var everySeason = season === 'All' ||
            (/summer/i.test(season) && /winter/i.test(season) && /desert/i.test(season));
        if (season && !everySeason) pills += '<span class="style-season">' + esc(season) + '</span>';
        if (s.is_rented) pills += '<span class="style-badge badge-rented">Rented</span>';
        if (s.is_progressive) pills += '<span class="style-badge badge-progressive">Prog.</span>';
        if (pills) html += '<div class="style-meta">' + pills + '</div>';

        if (s.in_shop && s.offers && s.offers.length) html += priceHtml(s.offers);

        if (s.vehicles.length > 0) {
            html += '<div class="style-vehicles">';
            html += 'Vehicles: ' + s.vehicles.map(esc).join(', ');
            html += '</div>';
        } else if (s.limits && s.limits.length) {
            html += '<div class="style-vehicles limits"><span class="limits-label">Vehicles:</span>' + limitsHtml(s.limits) + '</div>';
        } else {
            html += '<div class="style-vehicles universal">Vehicles: All</div>';
        }

        html += '</div>'; // card-content
        html += '</div>'; // style-card
        return html;
    }

    function render() {
        listEl.innerHTML = '';
        listEl.scrollTop = 0;
        cardEls = {};
        renderedCount = 0;
        countEl.textContent = countText();
        if (filteredStyles.length === 0) {
            listEl.innerHTML = storeNote() + '<div class="empty-state">' + emptyReason() + '</div>';
            updateScrollbarSoon();
            return;
        }
        appendCards();
    }

    // Cards are built a chunk at a time; the rest arrive as the list scrolls.
    function appendCards() {
        var end = Math.min(renderedCount + CHUNK, filteredStyles.length);
        if (end <= renderedCount) return;
        var html = renderedCount === 0 ? storeNote() : '';
        for (var i = renderedCount; i < end; i++) {
            // The styles made for this tank get a heading, and so does
            // everything after them.
            if (specificCount > 0 && i === 0) {
                html += sectionHtml('For ' + (dataVehicle || 'this tank'), specificCount, 'section-tank');
            } else if (specificCount > 0 && i === specificCount) {
                html += sectionHtml('All styles', filteredStyles.length - specificCount, 'section-all');
            }
            html += cardHtml(filteredStyles[i]);
        }
        var holder = document.createElement('div');
        holder.innerHTML = html;
        while (holder.firstChild) {
            var card = holder.firstChild;
            listEl.appendChild(card);
            var cardId = card.getAttribute('data-id');
            if (cardId) cardEls[cardId] = card;
        }
        renderedCount = end;
        updateScrollbarSoon();
    }

    function appendIfNearEnd() {
        if (renderedCount < filteredStyles.length &&
                listEl.scrollTop + listEl.clientHeight >= listEl.scrollHeight - 800) {
            appendCards();
        }
    }

    // -- Scrollbar: Gameface draws none of its own --
    function afterLayout(fn) {
        // Sizes are only right a frame or two after the page changes.
        requestAnimationFrame(function () { requestAnimationFrame(fn); });
    }

    // Only part of a long list is built: the rest is estimated from it.
    function listContentHeight() {
        var h = listEl.scrollHeight;
        if (renderedCount > 0 && filteredStyles.length > renderedCount) {
            h = h * filteredStyles.length / renderedCount;
        }
        return h;
    }

    function updateScrollbar() {
        if (!scrollEl || !listEl) return;
        var view = listEl.clientHeight;
        var content = listContentHeight();
        if (!view || content <= view + 1) {
            // Everything fits: no scrollbar.
            scrollEl.style.display = 'none';
            scrollGeom = null;
            return;
        }
        var panel = panelEl.getBoundingClientRect();
        var r = listEl.getBoundingClientRect();
        var track = Math.round(r.height) - 2 * SCROLL_PAD;
        var thumb = Math.max(SCROLL_MIN_THUMB, Math.round(track * view / content));
        scrollGeom = { top: r.top + SCROLL_PAD, track: track, thumb: thumb, view: view, content: content };
        scrollEl.style.display = 'block';
        scrollEl.style.top = Math.round(r.top - panel.top + SCROLL_PAD) + 'px';
        scrollEl.style.height = track + 'px';
        thumbEl.style.height = thumb + 'px';
        if (!scrollDragging) {
            var frac = Math.max(0, Math.min(1, listEl.scrollTop / (content - view)));
            thumbEl.style.top = Math.round((track - thumb) * frac) + 'px';
        }
    }

    function updateScrollbarSoon() {
        if (!scrollEl) return;
        updateScrollbar();
        afterLayout(updateScrollbar);
    }

    function onScrollbarDown(e) {
        if (!scrollGeom) return;
        var thumbTop = parseInt(thumbEl.style.top, 10) || 0;
        var y = e.clientY - scrollGeom.top;
        // On the thumb, keep hold of the point that was grabbed; on the
        // track, bring the middle of the thumb to the pointer.
        scrollGrip = (y >= thumbTop && y <= thumbTop + scrollGeom.thumb) ? y - thumbTop : scrollGeom.thumb / 2;
        scrollDragging = true;
        scrollEl.className = 'list-scroll dragging';
        hideTip();
        dragScrollbarTo(e.clientY);
        if (e.preventDefault) e.preventDefault();
    }

    function onScrollbarMove(e) {
        if (!scrollDragging) return;
        if (typeof e.buttons === 'number' && e.buttons === 0) {
            endScrollbarDrag();
            return;
        }
        dragScrollbarTo(e.clientY);
        if (e.preventDefault) e.preventDefault();
    }

    function dragScrollbarTo(clientY) {
        var g = scrollGeom;
        if (!g) return;
        var range = g.track - g.thumb;
        var top = Math.max(0, Math.min(range, clientY - g.top - scrollGrip));
        thumbEl.style.top = Math.round(top) + 'px';
        scrollTarget = (range > 0 ? top / range : 0) * (g.content - g.view);
        // Build the cards down to that point before scrolling to it.
        var total = filteredStyles.length;
        var need = Math.min(total, Math.ceil(total * (scrollTarget + g.view) / g.content) + CHUNK);
        var grew = renderedCount < need;
        while (renderedCount < need) appendCards();
        listEl.scrollTop = scrollTarget;
        if (grew) {
            afterLayout(function () {
                if (scrollDragging) listEl.scrollTop = scrollTarget;
            });
        }
    }

    function endScrollbarDrag() {
        if (!scrollDragging) return;
        scrollDragging = false;
        scrollEl.className = 'list-scroll';
        var target = scrollTarget;
        listEl.scrollTop = target;
        afterLayout(function () {
            if (!scrollDragging) {
                listEl.scrollTop = target;
                updateScrollbar();
            }
        });
    }

    // -- Event handlers --
    function onSearch() {
        searchQuery = searchEl.value.toLowerCase().trim();
        applyFilters();
    }

    function onViewClick(e) {
        setView(e.currentTarget.getAttribute('data-view'));
    }

    // The list keeps every card it has built, so changing the layout is a
    // class and nothing more. What does change is how many cards fill the
    // screen, so ask for more if the ones we have no longer reach the end.
    function setView(mode) {
        if (!mode || mode === viewMode) return;
        viewMode = mode;
        panelEl.classList.remove('view-list', 'view-grid');
        panelEl.classList.add('view-' + viewMode);
        for (var i = 0; i < viewBtns.length; i++) {
            var on = viewBtns[i].getAttribute('data-view') === viewMode;
            viewBtns[i].classList[on ? 'add' : 'remove']('active');
        }
        applyGrid();
        appendIfNearEnd();
        updateScrollbarSoon();
    }

    function onFilterClick(e) {
        setFilter(e.currentTarget.getAttribute('data-filter'));
        applyFilters();
    }

    function setFilter(name) {
        activeFilter = name;
        for (var i = 0; filterBtns && i < filterBtns.length; i++) {
            if (filterBtns[i].getAttribute('data-filter') === name) filterBtns[i].classList.add('active');
            else filterBtns[i].classList.remove('active');
        }
    }

    function onListClick(e) {
        var node = e.target;
        while (node && node !== listEl) {
            if (node.classList && node.classList.contains('style-card')) {
                // A style that does not fit the current vehicle is disabled.
                if (!node.classList.contains('incompatible')) selectCard(node);
                return;
            }
            node = node.parentNode;
        }
    }

    // Only the two affected cards change; the list is not rebuilt. A click
    // on the selected card keeps it selected: it only reopens the preview
    // screen if the player has left it.
    function selectCard(card) {
        var id = parseInt(card.getAttribute('data-id'), 10);
        if (selectedId === id) {
            if (!(detail && detail.preview && detail.id === id)) writePreviewRequest(id);
            return;
        }
        var prev = selectedId !== null ? cardEls[selectedId] : null;
        if (prev) prev.classList.remove('selected');
        selectedId = id;
        card.classList.add('selected');
        writePreviewRequest(id);
    }

    function writePreviewRequest(styleId) {
        if (IS_GAMEFACE) callModel('onPreview', { id: styleId || 0 });
    }

    function onClose() {
        if (IS_GAMEFACE) callModel('onClose');
    }

    // Apply and Buy work on the style that is on the preview screen, while
    // the open tab lists it: on Shop a style that is not on sale has no
    // button, and neither has one that is not owned on Owned.
    function applyInfo() {
        if (!(detail && detail.preview && detail.apply)) return null;
        for (var i = 0; i < allStyles.length; i++) {
            var s = allStyles[i];
            if (s.id !== detail.id) continue;
            if (activeFilter === 'owned' && !s.is_owned) return null;
            if (activeFilter === 'shop' && !s.in_shop) return null;
            break;
        }
        return detail.apply;
    }

    function updateApply() {
        if (!applyBtn) return;
        var info = applyInfo();
        // "Buy" on a style that is on sale and not owned yet, and on the
        // Shop tab before a style is picked.
        closeBuyMenu();
        var shopTab = activeFilter === 'shop';
        setActionButton(applyBtn, info, '', shopTab ? 'Buy' : 'Apply', shopTab
            ? 'Click a style first. Buy opens the page where it is sold; nothing is bought until you confirm there.'
            : 'Click a style first. Apply opens the customization screen with that style fitted; you confirm it there.');
    }

    function setActionButton(btn, info, extraClass, idleLabel, idleTip) {
        btn.className = 'btn-action btn-apply' + extraClass + (info && info.can ? '' : ' disabled');
        var label = esc((info && info.label) || idleLabel);
        var currencyIcon = info && info.can && info.currency ? CURRENCY_ICONS[info.currency] : '';
        btn.innerHTML = label + (currencyIcon ? ' ' + currencyIcon : '');
        btn.setAttribute('data-tip', info ? info.reason : idleTip);
    }

    function onApply() {
        var info = applyInfo();
        if (!info || !info.can) return;
        // Sold in several ways (gold, bonds, a bundle): Buy lists them.
        if (info.offers && info.offers.length > 1) {
            toggleBuyMenu(info.offers);
            return;
        }
        if (IS_GAMEFACE) callModel('onApply', { id: detail.id, offer: info.offer || 0 });
    }

    function buyMenuOpen() {
        return !!buyMenuEl && buyMenuEl.style.display !== 'none';
    }

    function closeBuyMenu() {
        if (buyMenuEl) buyMenuEl.style.display = 'none';
    }

    function toggleBuyMenu(offers) {
        if (!buyMenuEl) return;
        if (buyMenuOpen()) {
            closeBuyMenu();
            return;
        }
        var html = '';
        for (var i = 0; i < offers.length; i++) {
            var o = offers[i];
            var cls = o.currency === 'bonds' ? 'price-bonds' : o.currency === 'credits' ? 'price-credits' : 'price-gold';
            html += '<div class="buy-row" data-offer="' + (o.offer || 0) + '">' +
                '<span class="buy-price ' + cls + (o.short ? ' price-short' : '') + '">' +
                (o.full ? '<span class="price-full">' + esc(o.full) + '</span>' : '') +
                esc(o.price) + ' ' + (CURRENCY_ICONS[o.currency] || '') + '</span>' +
                '<span class="buy-text">' + esc(o.text) + '</span></div>';
        }
        var discounts = false;
        for (var d = 0; d < offers.length; d++) {
            if (offers[d].full) discounts = true;
        }
        buyMenuEl.className = 'buy-menu' + (discounts ? ' discounts' : '');
        buyMenuEl.innerHTML = html;
        // Its right edge lines up with the Buy button's.
        try {
            var panelBox = panelEl.getBoundingClientRect();
            var buttonBox = applyBtn.getBoundingClientRect();
            var right = Math.round(panelBox.right - buttonBox.right);
            if (right >= 0 && right < panelBox.width) buyMenuEl.style.right = right + 'px';
        } catch (err) { /* the stylesheet's place stands */ }
        buyMenuEl.style.display = 'block';
        hideTip();
    }

    function onBuyMenuClick(e) {
        var node = e.target;
        while (node && node !== buyMenuEl) {
            var offer = node.getAttribute && node.getAttribute('data-offer');
            if (offer !== null && offer !== undefined && offer !== '') {
                closeBuyMenu();
                hideTip();
                if (IS_GAMEFACE && detail) callModel('onApply', { id: detail.id, offer: parseInt(offer, 10) || 0 });
                return;
            }
            node = node.parentNode;
        }
    }

    // A click anywhere else puts the list away (the Buy button itself
    // toggles it).
    function onBuyMenuOutside(e) {
        if (!buyMenuOpen()) return;
        var node = e.target;
        while (node) {
            if (node === buyMenuEl || node === applyBtn) return;
            node = node.parentNode;
        }
        closeBuyMenu();
    }

    // -- Helpers --
    function hslToHex(h, s, l) {
        h = h % 360; if (h < 0) h += 360;
        s = s / 100; l = l / 100;
        var c = (1 - Math.abs(2 * l - 1)) * s;
        var x = c * (1 - Math.abs((h / 60) % 2 - 1));
        var m = l - c / 2;
        var r = 0, g = 0, b = 0;
        if (h < 60) { r = c; g = x; }
        else if (h < 120) { r = x; g = c; }
        else if (h < 180) { g = c; b = x; }
        else if (h < 240) { g = x; b = c; }
        else if (h < 300) { r = x; b = c; }
        else { r = c; b = x; }
        r = Math.round((r + m) * 255);
        g = Math.round((g + m) * 255);
        b = Math.round((b + m) * 255);
        return '#' + ((1 << 24) + (r << 16) + (g << 8) + b).toString(16).slice(1);
    }

    function getProceduralBg(s) {
        var hue = (s.id * 137) % 360;
        var sat = s.is_3d ? 30 : 15;
        var light = 18;
        if (s.season === 'Winter') { hue = 210; sat = 10; light = 25; }
        else if (s.season === 'Desert') { hue = 35; sat = 30; light = 20; }
        else if (s.season === 'Summer') { hue = 120; sat = 20; light = 16; }
        var c1 = hslToHex(hue, sat, light);
        var c2 = hslToHex((hue + 40) % 360, sat, 12);
        return 'linear-gradient(135deg, ' + c1 + ' 0%, ' + c2 + ' 100%)';
    }

    function esc(str) {
        if (!str) return '';
        return str.replace(/&/g, '&amp;').replace(/</g, '&lt;')
                  .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
    }

    // A price in full, with thousands separated: 1,750 and 75,000.
    function formatPrice(n) {
        return String(Math.round(n)).replace(/\B(?=(\d{3})+$)/g, ',');
    }

    // Fix scroll direction in Gameface (deltaY is inverted)
    if (IS_GAMEFACE) {
        document.addEventListener('wheel', function (e) {
            var list = document.getElementById('styles-list');
            if (list && list.contains(e.target)) {
                e.preventDefault();
                list.scrollTop += e.deltaY > 0 ? -60 : 60;
                appendIfNearEnd();
                updateScrollbar();
            }
        }, true);
    }

    // -- Public API --
    window.StyleCatalogue = {
        applyDetail: applyDetail,
        receiveData: receiveData,
        applyState: applyState,
        getState: function () {
            return { allStyles: allStyles, selectedId: selectedId, activeFilter: activeFilter };
        },
    };

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
