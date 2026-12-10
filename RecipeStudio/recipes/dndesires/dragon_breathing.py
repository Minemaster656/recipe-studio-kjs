from pathlib import Path

from RecipeStudio.recipes.create.common import SimpleProcessModule

ICONS = Path(__file__).parent.parent / "create" / "icons"


class DragonBreathingModule(SimpleProcessModule):
    id = "dndesires.dragon_breathing"
    title = "Dragon Breathing"
    order = 430
    category = "dndesires"
    recipe_type = "dndesires:dragon_breathing"
    custom_only = True
    group_input = True
    max_inputs = 4
    input_count = True
    description = (
        "Bulk dragon breathing: item group -> chance results (KubeJS custom only)"
    )
    icon = ICONS / "dragon_breathing_sail.png"
    requires = ("Create: Dreams and desires",)
    requires_icon = ICONS / "pumpkin_milkshake_bucket.png"


MODULE = DragonBreathingModule()
