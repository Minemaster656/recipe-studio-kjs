from pathlib import Path

from RecipeStudio.recipes.create.common import SimpleProcessModule

ICONS = Path(__file__).parent.parent / "create" / "icons"


class SandingModule(SimpleProcessModule):
    id = "dndesires.sanding"
    title = "Sanding"
    order = 420
    category = "dndesires"
    recipe_type = "dndesires:sanding"
    custom_only = True
    group_input = True
    max_inputs = 4
    input_count = True
    description = "Bulk sanding: item group -> chance results (KubeJS custom only)"
    icon = ICONS / "fan_sanding_catalyst.png"
    requires = ("Create: Dreams and desires",)
    requires_icon = ICONS / "pumpkin_milkshake_bucket.png"


MODULE = SandingModule()
