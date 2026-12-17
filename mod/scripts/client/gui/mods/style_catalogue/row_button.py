# -*- coding: utf-8 -*-
"""
The catalogue's hexagon, put inside the garage's own button row.

The garage's row (crew, vehicle, customization) is drawn by the client's
compiled hangar bundle, which maps over a fixed list of three and knows
nothing of mods. There is no slot to register in. What there is, since
OpenWG GameFace, is a way into the page the row lives on: a view model
carrying a `ModInjectModel` property makes the hangar load the scripts it
names, into the hangar's own document. From there a button can simply be
appended to the row, and the game's flexbox places it.

So this module does three small things:

- hangs a view component of ours off the vehicle menu, by patching
  `VehicleMenuPresenter._getChildComponents`;
- gives that component's model a `ModInjectModel`, naming row_button.js;
- carries the same payload and the same two commands as the standalone
  window in menu_button.py, so the page's half of the work is unchanged.

Everything here is optional. Without OpenWG GameFace installed `install()`
says so and does nothing, and menu_button.py places its own window instead.
The patch is kept on the presenter class rather than in a module global so
that reloading this package during development does not lose it.
"""
from __future__ import print_function

import weakref

import BigWorld

FEATURE = 'StyleCatalogueRowButton'
_MODULE = 'coui://gui/gameface/style_catalogue/row_button.js'

# Where the patch and the live models are kept, on the presenter class, so a
# reload of this package finds what an earlier load left behind.
_PATCHED = '_styleCatalogueRowButtonPatched'
_REGISTRY = '_styleCatalogueRowButtonModels'

# gf_mod_inject adds ModInjectModel as the first property, so ours follow it.
_PAYLOAD = 1

_installed = False
_payload = '{}'
_on_click = None
_on_hover = None


def _log(msg):
    BigWorld.logInfo('StyleCatalogue', 'Row button: %s' % msg, '')


def available():
    """Whether the hangar can be injected into at all."""
    try:
        import openwg_gameface  # noqa: F401
    except ImportError:
        return False
    return _layout_id() is not None


def _layout_id():
    try:
        from gui.impl.gen import R
        found = R.mods.style_catalogue.views.row_button()
    except Exception:
        return None
    return found or None


def _models():
    from gui.impl.lobby.hangar.presenters.vehicle_menu_presenter import VehicleMenuPresenter
    models = getattr(VehicleMenuPresenter, _REGISTRY, None)
    if models is None:
        models = weakref.WeakSet()
        setattr(VehicleMenuPresenter, _REGISTRY, models)
    return models


def install(on_click, on_hover):
    """Put the hexagon in the row. Returns whether it is there."""
    global _installed, _on_click, _on_hover
    _on_click, _on_hover = on_click, on_hover
    if _installed:
        return True
    if not available():
        _log('OpenWG GameFace is not installed: the hexagon is placed as a window instead.')
        return False
    try:
        from gui.impl.lobby.hangar.presenters.vehicle_menu_presenter import VehicleMenuPresenter
        if not getattr(VehicleMenuPresenter, _PATCHED, False):
            original = VehicleMenuPresenter._getChildComponents

            def _getChildComponents(presenter):
                children = original(presenter)
                try:
                    children = dict(children)
                    children[_layout_id()] = _make_view
                except Exception as e:
                    _log('could not add the hexagon to the row: %s' % e)
                return children

            VehicleMenuPresenter._getChildComponents = _getChildComponents
            setattr(VehicleMenuPresenter, _PATCHED, True)
            _log('installed in the garage\'s button row.')
        _installed = True
        return True
    except Exception as e:
        import traceback
        _log('install failed: %s' % e)
        _log(traceback.format_exc())
        return False


def set_payload(payload):
    """The same JSON the standalone window is given: what the page draws."""
    global _payload
    _payload = payload
    for model in list(_models()):
        try:
            model._setString(_PAYLOAD, payload)
        except Exception as e:
            _log('could not update a hexagon: %s' % e)


def _make_view():
    from frameworks.wulf import ViewModel
    from gui.impl.pub.view_component import ViewComponent

    class _RowButtonModel(ViewModel):

        def __init__(self):
            super(_RowButtonModel, self).__init__(properties=2, commands=2)

        def _initialize(self):
            super(_RowButtonModel, self)._initialize()
            from openwg_gameface import gf_mod_inject
            gf_mod_inject(self, FEATURE, modules=[_MODULE])
            self._addStringProperty('payload', _payload)
            self.onClick = self._addCommand('onClick')
            self.onHover = self._addCommand('onHover')

    view = ViewComponent(layoutID=_layout_id(), model=_RowButtonModel)
    model = view.getViewModel()
    model.onClick += _click
    model.onHover += _hover
    _models().add(model)
    return view


def _click(*args):
    if _on_click is not None:
        try:
            _on_click(*args)
        except Exception as e:
            _log('click failed: %s' % e)


def _hover(*args):
    if _on_hover is not None:
        try:
            _on_hover(*args)
        except Exception as e:
            _log('hover failed: %s' % e)
