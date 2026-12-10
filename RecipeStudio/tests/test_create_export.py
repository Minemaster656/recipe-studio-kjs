import json
import unittest
from types import SimpleNamespace

from RecipeStudio.model.ingredient import Ingredient
from RecipeStudio.recipes.create.common import (
    CreateEditorBase,
    custom_body,
    ingredient_json,
    result_json,
)
from RecipeStudio.recipes.createoreexcavation.common import vein_name_literal


def item(item_id: str, count: int = 1) -> Ingredient:
    return Ingredient(kind="item", id=item_id, count=count)


class CustomBodyTests(unittest.TestCase):
    def test_crushing_shape(self):
        body = custom_body(
            "event",
            "create:crushing",
            [item("minecraft:iron_ore")],
            [item("create:crushed_raw_iron"), item("create:experience_nugget")],
            processing_time=250,
        )
        self.assertTrue(body.startswith("event.custom("))
        payload = json.loads(body[len("event.custom(") : -1])
        self.assertEqual(payload["type"], "create:crushing")
        self.assertEqual(payload["processing_time"], 250)
        self.assertEqual(payload["ingredients"], [{"item": "minecraft:iron_ore"}])
        self.assertEqual(
            payload["results"],
            [{"id": "create:crushed_raw_iron"}, {"id": "create:experience_nugget"}],
        )

    def test_fluid_ingredient_shape(self):
        fluid = Ingredient(kind="fluid", id="minecraft:water", count=1, amount=250)
        self.assertEqual(
            ingredient_json(fluid),
            {"type": "neoforge:single", "fluid": "minecraft:water", "amount": 250},
        )

    def test_result_chance(self):
        result = result_json(
            Ingredient(kind="item", id="create:zinc_nugget", chance=0.5)
        )
        self.assertEqual(result, {"id": "create:zinc_nugget", "chance": 0.5})


class VeinNameTests(unittest.TestCase):
    def test_text_component_is_json(self):
        self.assertEqual(vein_name_literal("Test Vein"), '\'{"text": "Test Vein"}\'')

    def test_translate_component_is_json(self):
        self.assertEqual(
            vein_name_literal("block.minecraft.iron_ore", translate=True),
            '\'{"translate": "block.minecraft.iron_ore"}\'',
        )

    def test_single_quote_is_escaped_for_js(self):
        literal = vein_name_literal("Bob's vein")
        self.assertTrue(literal.startswith("'"))
        self.assertTrue(literal.endswith("'"))
        self.assertIn("Bob\\'s vein", literal)


class ExportModeTests(unittest.TestCase):
    def _editor(self, mode: str):
        editor = CreateEditorBase.__new__(CreateEditorBase)
        editor.ctx = SimpleNamespace(app=SimpleNamespace(create_export_mode=mode))
        return editor

    def test_addon_by_default(self):
        editor = CreateEditorBase.__new__(CreateEditorBase)
        editor.ctx = SimpleNamespace(app=SimpleNamespace())
        self.assertFalse(editor.use_custom())

    def test_custom_mode(self):
        self.assertTrue(self._editor("custom").use_custom())
        self.assertFalse(self._editor("addon").use_custom())


class NewModuleMetadataTests(unittest.TestCase):
    def test_powergrid_and_dnd_are_custom_only(self):
        from RecipeStudio.recipes.dndesires.dragon_breathing import MODULE as dragon
        from RecipeStudio.recipes.dndesires.sanding import MODULE as sanding
        from RecipeStudio.recipes.dndesires.seething import MODULE as seething
        from RecipeStudio.recipes.powergrid.magnetization import MODULE as magnet

        for module, requirement in (
            (magnet, "Create: Powergrid"),
            (seething, "Create: Dreams and desires"),
            (sanding, "Create: Dreams and desires"),
            (dragon, "Create: Dreams and desires"),
        ):
            self.assertTrue(module.custom_only)
            self.assertIn(requirement, module.requires)
            self.assertTrue(module.icon.exists())
            self.assertTrue(module.requires_icon.exists())

    def test_item_application_requires_create(self):
        from RecipeStudio.recipes.create.item_application import MODULE

        self.assertEqual(MODULE.id, "create.item_application")
        self.assertEqual(MODULE.requires, ("Create",))
        self.assertTrue(MODULE.icon.exists())

    def test_custom_only_serializes_even_in_addon_mode(self):
        from RecipeStudio.recipes.powergrid.magnetization import MODULE
        from RecipeStudio.recipes.create.common import SimpleProcessEditor

        editor = SimpleProcessEditor.__new__(SimpleProcessEditor)
        editor.module = MODULE
        editor.ctx = SimpleNamespace(app=SimpleNamespace(create_export_mode="addon"))
        editor.input_group = SimpleNamespace(
            ingredients=lambda: [item("create:crushed_raw_iron")]
        )
        editor.inputs = []
        editor.output_group = SimpleNamespace(
            ingredients=lambda: [
                Ingredient(kind="item", id="minecraft:iron_nugget", chance=0.4, count=3)
            ]
        )
        editor.time = None
        body = editor.serialize()
        self.assertTrue(body.startswith("event.custom("))
        self.assertIn('"type": "powergrid:magnetization"', body)
        self.assertIn('"chance": 0.4', body)


if __name__ == "__main__":
    unittest.main()
