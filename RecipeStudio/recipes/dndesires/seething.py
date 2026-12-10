from pathlib import Path

from RecipeStudio.recipes.create.common import SimpleProcessModule

ICONS = Path(__file__).parent.parent / "create" / "icons"


class SeethingModule(SimpleProcessModule):
    id = "dndesires.seething"
    title = "Seething"
    order = 410
    category = "dndesires"
    recipe_type = "dndesires:seething"
    custom_only = True
    group_input = True
    max_inputs = 4
    input_count = True
    description = "Bulk seething: item group -> chance results (KubeJS custom only)"
    icon = ICONS / "fan_seething_catalyst.png"
    requires = ("Create: Dreams and desires",)
    requires_icon = ICONS / "pumpkin_milkshake_bucket.png"


MODULE = SeethingModule()
