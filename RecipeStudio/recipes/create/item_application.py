from pathlib import Path

import customtkinter as ctk

from RecipeStudio.components.create_widgets import IngredientGroup
from RecipeStudio.components.slot import Slot
from RecipeStudio.recipes.base import (
    EditorContext,
    RecipeEditor,
    RecipeModule,
    ingredient_from_state,
    ingredients_from_state,
)
from RecipeStudio.recipes.create.common import (
    CreateEditorBase,
    custom_body,
    native_body,
)
from RecipeStudio.theme import COLORS, FONT_UI_SMALL


class ItemApplicationEditor(CreateEditorBase):
    def __init__(self, master, ctx: EditorContext, module: "ItemApplicationModule"):
        super().__init__(master, ctx, module)
        self.base: Slot
        self.addition: Slot
        self.outputs: IngredientGroup
        self._build()

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        offset = self.build_requires()
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.grid(row=offset, column=0, padx=24, pady=(26, 8))

        left = ctk.CTkFrame(top, fg_color="transparent")
        left.grid(row=0, column=0)

        ctk.CTkLabel(
            left,
            text="BASE (depot input)",
            text_color=COLORS["text_muted"],
            font=("DejaVu Sans", 9, "bold"),
        ).pack(pady=(0, 4))
        self.base = self.slot(left, size=54, allow_count=True, allow_tag=True)
        self.base.pack()

        ctk.CTkLabel(
            left,
            text="+",
            text_color=COLORS["text_dim"],
            font=("DejaVu Sans", 18, "bold"),
        ).pack(pady=4)

        ctk.CTkLabel(
            left,
            text="APPLIED ITEM (held)",
            text_color=COLORS["text_muted"],
            font=("DejaVu Sans", 9, "bold"),
        ).pack(pady=(0, 4))
        self.addition = self.slot(left, size=54, allow_count=True, allow_tag=True)
        self.addition.pack()

        self.arrow(top).grid(row=0, column=1, padx=24)

        right = ctk.CTkFrame(top, fg_color="transparent")
        right.grid(row=0, column=2)
        ctk.CTkLabel(
            right,
            text="RESULTS (chance)",
            text_color=COLORS["text_muted"],
            font=("DejaVu Sans", 9, "bold"),
        ).pack(anchor="w", pady=(0, 4))
        self.outputs = IngredientGroup(
            right,
            self.ctx.app,
            max_items=6,
            slot_size=46,
            allow_chance=True,
            allow_count=True,
            on_change=self.changed,
        )
        self.outputs.pack(anchor="w")

        ctk.CTkLabel(
            self,
            text="Brass hand applies the second item to the depot item.",
            text_color=COLORS["text_dim"],
            font=FONT_UI_SMALL,
        ).grid(row=offset + 1, column=0, pady=(0, 14))

    def validate(self) -> list[str]:
        errors: list[str] = []
        if self.base.ingredient.is_empty:
            errors.append("Add the base depot item")
        if self.addition.ingredient.is_empty:
            errors.append("Add the applied item")
        if not self.outputs.ingredients():
            errors.append("Add at least one result")
        return errors

    def serialize(self, event_var: str = "event") -> str:
        if self.validate():
            return ""
        inputs = [self.base.ingredient, self.addition.ingredient]
        outputs = self.outputs.ingredients()
        if self.use_custom():
            return custom_body(event_var, "create:item_application", inputs, outputs)
        return native_body(event_var, "item_application", inputs, outputs)

    def clear(self) -> None:
        self.base.clear(notify=False)
        self.addition.clear(notify=False)
        self.outputs.clear(notify=False)
        self.changed()

    def main_output(self):
        out = self.outputs.ingredients()
        return out[0] if out else None

    def get_state(self) -> dict:
        return {
            "base": self.base.ingredient.to_dict(),
            "addition": self.addition.ingredient.to_dict(),
            "outputs": [i.to_dict() for i in self.outputs.ingredients()],
        }

    def set_state(self, state: dict) -> None:
        self.base.set_ingredient(ingredient_from_state(state.get("base")), notify=False)
        self.addition.set_ingredient(
            ingredient_from_state(state.get("addition")), notify=False
        )
        self.outputs.set_ingredients(ingredients_from_state(state.get("outputs")))
        self.changed()


class ItemApplicationModule(RecipeModule):
    id = "create.item_application"
    title = "Item Application"
    order = 125
    category = "create"
    description = "Brass hand: apply an item to a depot input"
    icon = Path(__file__).with_name("icons") / "brass_hand.png"
    requires = ("Create",)
    requires_icon = Path(__file__).with_name("icons") / "brass_hand.png"

    def create_editor(self, parent, ctx: EditorContext) -> RecipeEditor:
        return ItemApplicationEditor(parent, ctx, self)


MODULE = ItemApplicationModule()
