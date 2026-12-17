// The catalogue's hexagon, drawn inside the garage's own button row.
//
// OpenWG GameFace injects this module into the hangar's page, so the code
// below runs in the same document as the garage's crew, vehicle and
// customization buttons. The hexagon is a CLONE of one of those buttons:
// the client's own stylesheet paints it and the row's flexbox places it, so
// nothing here measures the screen, the interface scale or the row. That is
// the whole point of the exercise -- the window this replaced had to work
// all of it out, and got it wrong whenever another mod sat in the same spot.
//
// The class names the client gives these elements carry a content hash
// (MenuButton_3f57027c) that is rebuilt every client version, so no exact
// name is written down here. Everything is found by prefix, or inherited by
// cloning.

const FEATURE = 'StyleCatalogueRowButton';
// The row itself. Both halves are prefixes: the hashes move, the names do not.
const ROW = 'div[class^="VehicleMenu_menu_"] div[class^="VehicleMenuWidget_"]';
const MARK = 'StyleCatalogueButton';
const ICON = 'img://gui/maps/icons/hangar/vehicleMenu/upscale/quickTraining.png';

let resId = 0;
let button = null;
let hovered = false;
let payload = {};

function model() {
    return resId ? window.subViews.get(resId)?.model : null;
}

function call(name, arg) {
    const m = model();
    if (m && typeof m[name] === 'function') {
        try {
            m[name](arg);
        } catch (error) {
            console.error(`StyleCatalogue: ${name} failed`, error);
        }
    }
}

function isMenuButton(element) {
    return Array.from(element.classList).some((name) => name.startsWith('MenuButton_'));
}

// One of the game's own buttons, to copy. The last one, so ours lands next
// to the customization button rather than inheriting a hover or open state
// from whichever button the mouse happens to be on.
function template(row) {
    const own = Array.from(row.children).filter(
        (element) => !element.classList.contains(MARK) && isMenuButton(element));
    return own.length ? own[own.length - 1] : null;
}

// The three plates the game stacks behind an icon: normal, opened, hovered.
// It swaps them with a class that sets opacity to 0; ours are set inline,
// which needs no class name and survives the next client version.
function plates() {
    return button ? Array.from(button.querySelectorAll('[class*="MenuButton_background_"]')) : [];
}

function paint() {
    if (!button) return;
    const [normal, opened, hover] = plates();
    const off = payload.disabled ? true : false;
    if (normal) normal.style.opacity = hovered && !off ? '0' : '1';
    if (opened) opened.style.opacity = '0';
    if (hover) hover.style.opacity = hovered && !off ? '1' : '0';
    button.style.cursor = off ? 'default' : 'pointer';
    button.style.opacity = off ? '0.45' : '1';
}

function setIcon() {
    const box = button.querySelector('[class*="MenuButton_icon_"]');
    if (!box) return;
    const image = box.tagName === 'IMG' ? box : box.querySelector('img');
    if (image) {
        image.src = ICON;
    } else {
        box.style.backgroundImage = `url("${ICON}")`;
        box.style.backgroundSize = 'contain';
        box.style.backgroundRepeat = 'no-repeat';
        box.style.backgroundPosition = 'center';
    }
}

// The gap between two of the game's buttons comes from a `+` rule, which
// applies to ours as well because the clone keeps the class. Where it does
// not -- a client that changes the rule -- the gap is measured and copied.
function space(row) {
    if (!button) return;
    const own = Array.from(row.children).filter(
        (element) => element !== button && isMenuButton(element) && element.offsetWidth);
    for (let i = 1; i < own.length; i++) {
        const gap = own[i].offsetLeft - (own[i - 1].offsetLeft + own[i - 1].offsetWidth);
        if (gap > 0 && !parseFloat(getComputedStyle(button).marginLeft)) {
            button.style.marginLeft = `${gap}px`;
        }
        if (gap > 0) return;
    }
}

function build(row) {
    const source = template(row);
    if (!source) return;
    button = source.cloneNode(true);
    button.classList.add(MARK);
    // A state the copied button was in is not ours: opened, disabled, the
    // warning tint. Only the root element carries those; the plates below it
    // keep their own classes, which is what hides two of the three.
    for (const name of Array.from(button.classList)) {
        if (name.includes('__')) button.classList.remove(name);
    }
    button.removeAttribute('data-test-id');
    setIcon();
    button.addEventListener('mouseenter', (event) => {
        hovered = true;
        paint();
        if (!payload.disabled) {
            call('onHover', { over: 1, x: Math.round(event.clientX), y: Math.round(event.clientY) });
        }
    });
    button.addEventListener('mouseleave', () => {
        hovered = false;
        paint();
        call('onHover', { over: 0, x: 0, y: 0 });
    });
    button.addEventListener('click', () => {
        if (!payload.disabled) call('onClick', {});
    });
    row.appendChild(button);
    space(row);
    paint();
}

// The hangar rebuilds this row whenever it re-renders, which takes our
// button with it. Rather than guess when, the document is watched and the
// button put back whenever the row is there without it.
function watch() {
    const check = () => {
        const row = document.querySelector(ROW);
        if (!row) {
            button = null;
            return;
        }
        if (!button || !row.contains(button)) {
            button = null;
            build(row);
        }
    };
    new MutationObserver(check).observe(document.body, { childList: true, subtree: true });
    check();
}

function readPayload() {
    const m = model();
    if (!m) return;
    try {
        payload = JSON.parse(m.payload || '{}') || {};
    } catch (error) {
        payload = {};
    }
    paint();
}

engine.whenReady.then(() => {
    for (const id of window.subViews.ids()) {
        if (window.subViews.get(id)?.model?.ModInjectModel?.name === FEATURE) {
            resId = id;
            break;
        }
    }
    if (!resId) {
        console.error('StyleCatalogue: the hangar has no row button model');
        return;
    }
    engine.on('viewEnv.onDataChanged', readPayload);
    viewEnv.addDataChangedCallback('model', resId, true);
    readPayload();
    watch();
});
