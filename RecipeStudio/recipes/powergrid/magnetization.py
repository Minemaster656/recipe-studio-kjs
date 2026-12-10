from pathlib import Path

from RecipeStudio.recipes.create.common import SimpleProcessModule

ICONS = Path(__file__).parent.parent / "create" / "icons"


class MagnetizationModule(SimpleProcessModule):
    id = "powergrid.magnetization"
    title = "Magnetization"
    order = 400
    category = "powergrid"
    recipe_type = "powergrid:magnetization"
    custom_only = True
    description = "Powergrid: one input -> chance results (KubeJS custom only)"
    icon = ICONS / "electromagnet.png"
    requires = ("Create: Powergrid",)
    requires_icon = ICONS / "electric_motor.png"


MODULE = MagnetizationModule()
