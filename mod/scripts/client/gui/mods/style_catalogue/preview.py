# -*- coding: utf-8 -*-
"""
Style preview - applies a style to the hangar vehicle without saving it.

Uses the same pattern as CamoSelector: monkey-patches
HangarVehicleAppearance._getActiveOutfit to return a custom outfit
built from the selected style, then calls g_currentVehicle.refreshModel().

Based on decompiled source analysis:
  - gui/hangar_vehicle_appearance.py -> HangarVehicleAppearance._getActiveOutfit
  - vehicle_outfit/outfit.py -> Outfit
  - vehicle_systems/camouflages.py -> getStyleProgressionOutfit
  - CurrentVehicle.py -> g_currentVehicle
"""
from __future__ import print_function

from copy import deepcopy
import BigWorld

_original_getActiveOutfit = None
_preview_outfit = None
_preview_style_id = None

# WoT imports - wrapped for safety
_HAS_API = False
try:
    from gui.hangar_vehicle_appearance import HangarVehicleAppearance
    from vehicle_outfit.outfit import Outfit
    from items.customizations import CustomizationOutfit, createNationalEmblemComponents
    from items.components.c11n_constants import SeasonType, ItemTags
    from items.vehicles import g_cache
    from CurrentVehicle import g_currentVehicle
    from gui import g_tankActiveCamouflage

    try:
        from vehicle_systems.camouflages import getStyleProgressionOutfit
    except ImportError:
        getStyleProgressionOutfit = None

    _HAS_API = True
except ImportError as e:
    BigWorld.logInfo('StyleCatalogue', 'Preview API import failed: %s' % str(e), '')


def preview_style(style_id):
    """
    Preview a style on the current hangar vehicle.
    Pass None to clear the preview and restore the original outfit.
    """
    global _preview_outfit, _preview_style_id

    if not _HAS_API:
        BigWorld.logInfo('StyleCatalogue', 'Preview not available (missing API).', '')
        return False

    if style_id is None:
        return clear_preview()

    _preview_style_id = style_id

    try:
        vehicle = g_currentVehicle.item
        if vehicle is None:
            BigWorld.logInfo('StyleCatalogue', 'No vehicle selected.', '')
            return False

        vDesc = vehicle.descriptor

        # Look up the style descriptor
        c20 = g_cache.customization20()
        if style_id not in c20.styles:
            BigWorld.logInfo('StyleCatalogue', 'Style %d not found in cache.' % style_id, '')
            return False

        style_desc = c20.styles[style_id]

        # Determine the active season
        descCD = vDesc.type.compactDescr
        active_season = g_tankActiveCamouflage.get(descCD, SeasonType.SUMMER)

        # Build the outfit from the style descriptor
        vehicleCD = vDesc.makeCompactDescr()

        if active_season in style_desc.outfits:
            component = deepcopy(style_desc.outfits[active_season])
        else:
            # Fall back to any available season
            for season in (SeasonType.SUMMER, SeasonType.WINTER, SeasonType.DESERT):
                if season in style_desc.outfits:
                    component = deepcopy(style_desc.outfits[season])
                    break
            else:
                component = CustomizationOutfit()

        # Add national emblems if needed
        if hasattr(style_desc, 'tags') and ItemTags.ADD_NATIONAL_EMBLEM in style_desc.tags:
            component.decals.extend(createNationalEmblemComponents(vDesc))

        _preview_outfit = Outfit(component=component, vehicleCD=vehicleCD)

        # Apply progression if available
        if getStyleProgressionOutfit and hasattr(style_desc, 'isProgressive') and style_desc.isProgressive:
            _preview_outfit = getStyleProgressionOutfit(_preview_outfit, 0, active_season)

        # Install the monkey-patch and refresh
        _install_patch()
        g_currentVehicle.refreshModel(_preview_outfit)

        BigWorld.logInfo('StyleCatalogue', 'Previewing style %d.' % style_id, '')
        return True

    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Preview failed: %s' % str(e), '')
        _preview_outfit = None
        _preview_style_id = None
        return False


def clear_preview():
    """Remove the preview and restore original vehicle appearance."""
    global _preview_outfit, _preview_style_id
    if _preview_outfit is None and _preview_style_id is None:
        return True
    _preview_outfit = None
    _preview_style_id = None
    _remove_patch()

    if _HAS_API:
        try:
            g_currentVehicle.refreshModel(None)
        except Exception as e:
            BigWorld.logInfo('StyleCatalogue', 'Model refresh failed: %s' % str(e), '')

    BigWorld.logInfo('StyleCatalogue', 'Preview cleared.', '')
    return True


def get_preview_style_id():
    """Return the currently previewed style ID, or None."""
    return _preview_style_id


def _install_patch():
    """Monkey-patch the hangar outfit method."""
    global _original_getActiveOutfit
    if _original_getActiveOutfit is None:
        _original_getActiveOutfit = HangarVehicleAppearance._getActiveOutfit
    HangarVehicleAppearance._getActiveOutfit = _patched_getActiveOutfit


def _remove_patch():
    """Restore the original hangar outfit method."""
    global _original_getActiveOutfit
    if _original_getActiveOutfit is not None:
        HangarVehicleAppearance._getActiveOutfit = _original_getActiveOutfit
        _original_getActiveOutfit = None


def _patched_getActiveOutfit(self, vDesc):
    """Return the preview outfit if set, otherwise fall back to original."""
    if _preview_outfit is not None:
        return _preview_outfit
    return _original_getActiveOutfit(self, vDesc)
