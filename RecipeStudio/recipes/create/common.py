"""Shared code generation and layouts for Create recipe modules."""

from __future__ import annotations

import json
from pathlib import Path

import customtkinter as ctk

from RecipeStudio.components.create_widgets import IngredientGroup
from RecipeStudio.components.slot import Slot
from RecipeStudio.components.time_field import TimeField
from RecipeStudio.model.ingredient import Ingredient, normalize_fluid_id
from RecipeStudio.recipes.base import (
    EditorContext,
    RecipeEditor,
    RecipeModule,
    ingredient_from_state,
    ingredients_from_state,
)
from RecipeStudio.services.codegen import item_literal
from RecipeStudio.theme import COLORS, FONT_UI_SMALL


def ingredient_json(ing: Ingredient) -> dict:
    if ing.kind == "tag":
        data = {"tag": ing.id.lstrip("#")}
        if ing.count > 1:
            data["count"] = int(ing.count)
        return data
    if ing.kind == "fluid":
        return {
            "type": "neoforge:single",
            "fluid": normalize_fluid_id(ing.id),
            "amount": int(ing.amount or 1000),
        }
    data = {"item": ing.id}
    if ing.count > 1:
        data["count"] = int(ing.count)
    return data


def result_json(ing: Ingredient) -> dict:
    if ing.kind == "fluid":
        return {"id": normalize_fluid_id(ing.id), "amount": int(ing.amount or 1000)}
    data = {"id": ing.id}
    if ing.count > 1:
        data["count"] = int(ing.count)
    if ing.chance is not None:
        data["chance"] = round(float(ing.chance), 3)
    return data


class RequiresBadge(ctk.CTkFrame):
    """Outlined plaque listing the mods a recipe depends on."""

    def __init__(
        self,
        master,
        mods: tuple[str, ...],
        icon: Path | None = None,
    ):
        super().__init__(
            master,
            fg_color=COLORS["panel_alt"],
            border_width=1,
            border_color=COLORS["slot_border"],
            corner_radius=8,
        )
        self._icon_image = self._load_icon(icon)
        column = 0
        if self._icon_image is not None:
            ctk.CTkLabel(self, text="", image=self._icon_image).grid(
                row=0, column=0, padx=(9, 5), pady=4
            )
            column = 1
        ctk.CTkLabel(
            self,
            text=f"requires {', '.join(mods)}",
            text_color=COLORS["text_muted"],
            font=("DejaVu Sans", 9, "bold"),
        ).grid(row=0, column=column, padx=(0, 10), pady=4)

    @staticmethod
    def _load_icon(path: Path | None):
        if path is None:
            return None
        try:
            from PIL import Image

            with Image.open(path) as source:
                image = source.convert("RGBA")
            return ctk.CTkImage(light_image=image, dark_image=image, size=(18, 18))
        except Exception:
            return None


def custom_body(
    event_var: str,
    recipe_type: str,
    ingredients: list[Ingredient],
    results: list[Ingredient],
    **extra,
) -> str:
    recipe: dict = {
        "ingredients": [ingredient_json(i) for i in ingredients],
        "results": [result_json(i) for i in results],
    }
    recipe.update(extra)
    recipe["type"] = recipe_type
    return f"{event_var}.custom({json.dumps(recipe, indent=2, ensure_ascii=False)})"


def js_array(items: list[str], indent: int = 2) -> str:
    """Format a JS array, keeping short arrays on one line."""
    if not items:
        return "[]"
    if len(items) == 1:
        return f"[{items[0]}]"
    pad = " " * indent
    inner = ",\n".join(f"{pad}  {item}" for item in items)
    return "[\n" + inner + "\n" + pad + "]"


def native_body(
    event_var: str,
    method: str,
    ingredients: list[Ingredient],
    results: list[Ingredient],
    *,
    processing_time: int | None = None,
    heat: str | None = None,
    keep_held: bool = False,
) -> str:
    """Emit a native KubeJS Create recipe call.

    Chances are carried by ``CreateItem.of(...)`` so KubeJS/Create never has
    to re-parse a custom JSON object.
    """
    result_literals = [item_literal(i, output=True) for i in results]
    input_literals = [item_literal(i) for i in ingredients]
    result_literals = [x for x in result_literals if x]
    input_literals = [x for x in input_literals if x]

    body = (
        f"{event_var}.recipes.create.{method}(\n"
        f"  {js_array(result_literals)},\n"
        f"  {js_array(input_literals)}\n"
        ")"
    )
    chains: list[str] = []
    if processing_time is not None:
        chains.append(f"processingTime({int(processing_time)})")
    if heat == "heated":
        chains.append("heated()")
    elif heat == "superheated":
        chains.append("superheated()")
    if keep_held:
        chains.append("keepHeldItem()")
    if chains:
        body += "." + ".".join(chains)
    return body


class CreateEditorBase(RecipeEditor):
    def __init__(self, master, ctx: EditorContext, module: RecipeModule):
        super().__init__(master, ctx, module)
        self.grid_columnconfigure(0, weight=1)

    def title(self, text: str):
        return ctk.CTkLabel(
            self,
            text=text,
            text_color=COLORS["text_muted"],
            font=("DejaVu Sans", 9, "bold"),
        )

    def hint(self, text: str):
        return ctk.CTkLabel(
            self,
            text=text,
            text_color=COLORS["text_dim"],
            font=("DejaVu Sans", 9),
        )

    def slot(self, master, **kwargs) -> Slot:
        kwargs.setdefault("on_change", self.changed)
        return Slot(master, self.ctx.app, **kwargs)

    def use_custom(self) -> bool:
        """True when Create recipes should be exported as raw JSON."""
        return str(getattr(self.ctx.app, "create_export_mode", "addon")) == "custom"

    def build_requires(self) -> int:
        """Add the requires plaque and return the number of occupied rows."""
        mods = tuple(getattr(self.module, "requires", ()) or ())
        if not mods:
            return 0
        badge = RequiresBadge(self, mods, getattr(self.module, "requires_icon", None))
        badge.grid(row=0, column=0, sticky="w", padx=22, pady=(12, 0))
        return 1

    def body(self, **extra) -> str:
        raise NotImplementedError

    @staticmethod
    def arrow(master):
        return ctk.CTkLabel(
            master,
            text="→",
            text_color=COLORS["text_dim"],
            font=("DejaVu Sans", 24, "bold"),
        )


class SimpleProcessEditor(CreateEditorBase):
    """Single-input or group-input recipe with chance outputs."""

    def __init__(
        self,
        master,
        ctx: EditorContext,
        module: "SimpleProcessModule",
    ):
        super().__init__(master, ctx, module)
        self.module = module
        self.inputs: list[Slot] = []
        self.input_group: IngredientGroup | None = None
        self.output_group: IngredientGroup
        self.time: TimeField | None = None
        self._build()

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        offset = self.build_requires()
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.grid(row=offset, column=0, padx=22, pady=(22, 8))

        in_frame = ctk.CTkFrame(top, fg_color="transparent")
        in_frame.grid(row=0, column=0)
        ctk.CTkLabel(
            in_frame,
            text="INPUT" if not self.module.group_input else "INPUTS",
            text_color=COLORS["text_muted"],
            font=("DejaVu Sans", 9, "bold"),
        ).pack(anchor="w", pady=(0, 4))
        if self.module.group_input:
            self.input_group = IngredientGroup(
                in_frame,
                self.ctx.app,
                max_items=self.module.max_inputs,
                slot_size=44,
                allow_count=self.module.input_count,
                on_change=self.changed,
            )
            self.input_group.pack(anchor="w")
        else:
            slot = self.slot(
                in_frame,
                size=58,
                allow_count=self.module.input_count,
                max_count=64,
                allow_tag=True,
            )
            slot.pack()
            self.inputs.append(slot)

        self.arrow(top).grid(row=0, column=1, padx=20)

        out_frame = ctk.CTkFrame(top, fg_color="transparent")
        out_frame.grid(row=0, column=2)
        ctk.CTkLabel(
            out_frame,
            text="RESULTS (chance)",
            text_color=COLORS["text_muted"],
            font=("DejaVu Sans", 9, "bold"),
        ).pack(anchor="w", pady=(0, 4))
        self.output_group = IngredientGroup(
            out_frame,
            self.ctx.app,
            max_items=6,
            slot_size=46,
            allow_chance=True,
            allow_count=True,
            on_change=self.changed,
        )
        self.output_group.pack(anchor="w")

        options = ctk.CTkFrame(self, fg_color="transparent")
        options.grid(row=offset + 1, column=0, pady=(4, 16))
        if self.module.default_ticks is not None:
            ctk.CTkLabel(
                options,
                text="Processing time",
                text_color=COLORS["text_muted"],
                font=FONT_UI_SMALL,
            ).pack(side="left", padx=(0, 8))
            self.time = TimeField(
                options,
                default_ticks=self.module.default_ticks,
                on_change=self.changed,
                width=110,
            )
            self.time.pack(side="left")
        self.hint("Chance: Alt+wheel. Count: wheel. RMB a slot for exact values.").grid(
            row=offset + 2, column=0, pady=(0, 14)
        )

    def _ingredients(self) -> list[Ingredient]:
        if self.input_group is not None:
            return self.input_group.ingredients()
        return [s.ingredient.copy() for s in self.inputs if not s.is_empty]

    def _results(self) -> list[Ingredient]:
        return self.output_group.ingredients()

    def validate(self) -> list[str]:
        errors: list[str] = []
        if not self._ingredients():
            errors.append("Add at least one input")
        if not self._results():
            errors.append("Add at least one result")
        return errors

    def serialize(self, event_var: str = "event") -> str:
        if self.validate():
            return ""
        ticks = (
            int(self.time.get_ticks())
            if self.time is not None and self.time.get_ticks() is not None
            else None
        )
        if self.module.custom_only or self.use_custom():
            extra = {}
            if ticks is not None:
                extra["processing_time"] = ticks
            return custom_body(
                event_var,
                self.module.recipe_type,
                self._ingredients(),
                self._results(),
                **extra,
            )
        method = self.module.recipe_type.split(":", 1)[-1]
        return native_body(
            event_var,
            method,
            self._ingredients(),
            self._results(),
            processing_time=ticks,
        )

    def clear(self) -> None:
        if self.input_group is not None:
            self.input_group.clear(notify=False)
        for slot in self.inputs:
            slot.clear(notify=False)
        self.output_group.clear(notify=False)
        if self.time is not None:
            self.time.clear()
        self.changed()

    def main_output(self) -> Ingredient | None:
        results = self._results()
        return results[0] if results else None

    def get_state(self) -> dict:
        return {
            "inputs": [ingredient.to_dict() for ingredient in self._ingredients()],
            "outputs": [ingredient.to_dict() for ingredient in self._results()],
            "processing_time": self.time.get_ticks() if self.time is not None else None,
        }

    def set_state(self, state: dict) -> None:
        inputs = ingredients_from_state(state.get("inputs"))
        if self.input_group is not None:
            self.input_group.set_ingredients(inputs[: self.module.max_inputs])
        else:
            for slot in self.inputs:
                slot.clear(notify=False)
            if inputs:
                self.inputs[0].set_ingredient(inputs[0], notify=False)
        self.output_group.set_ingredients(ingredients_from_state(state.get("outputs")))
        if self.time is not None:
            ticks = state.get("processing_time")
            self.time.set_ticks(int(ticks) if ticks is not None else None)
        self.changed()


class SimpleProcessModule(RecipeModule):
    recipe_type = "create:crushing"
    group_input = False
    max_inputs = 1
    input_count = False
    default_ticks = None
    # Mods without a KubeJS recipe schema must always use event.custom(...),
    # even when the global Create export mode is "native addon".
    custom_only = False
    create_class = SimpleProcessEditor

    def create_editor(self, parent, ctx: EditorContext) -> RecipeEditor:
        return self.create_class(parent, ctx, self)


__all__ = [
    "CreateEditorBase",
    "RequiresBadge",
    "SimpleProcessEditor",
    "SimpleProcessModule",
    "custom_body",
    "ingredient_json",
    "js_array",
    "native_body",
    "result_json",
]
