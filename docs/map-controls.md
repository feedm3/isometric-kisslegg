# Map controls and discovery

## Optionen

The lower-left **Optionen** menu groups **Vollbild** and **Mein Standort** with the place-name and animation switches. Request location only when the visitor chooses **Mein Standort**. Its result appears on the map after the menu closes.

**Vollbild** fills the browser viewport with the existing map. A tap on empty ground or Escape restores the controls. Keep the scene camera, zoom, labels and motion settings intact. Tapping an actor still selects it, and double taps still zoom. The editor keeps its own tools.

## Entdecken

The **Entdecken** button opens the guide. Its **Szenen** heading sits above the scene list. Shared place links still open their details under **Entdecken**. **Zu den Szenen** returns to the list and moves keyboard focus to its heading.

## Press and toggle feedback

Use `:active` to acknowledge a mouse press or a touchscreen tap on a zoom button. In a Chromium mobile-emulation check, the active state appeared as the tap completed. Gate optional hover styling with `(hover: hover)` and preserve the keyboard focus outline. [CSS activation and focus selectors](https://www.w3.org/TR/selectors-4/#the-active-pseudo) · [CSS hover capability](https://www.w3.org/TR/mediaqueries-4/#hover)

After release, the position of each **Optionen** switch thumb should reflect its `aria-checked` value. For scene buttons that follow a moving vehicle, style the tracking state from `aria-pressed`. These attributes also communicate the current state to assistive technology. [ARIA switch pattern](https://www.w3.org/WAI/ARIA/apg/patterns/switch/) · [ARIA button pattern](https://www.w3.org/WAI/ARIA/apg/patterns/button/)

With reduced motion enabled, show the final thumb position immediately and use a static press cue. When animating an icon or thumb, prefer `transform` for movement and `opacity` for fades. Both can run at the compositing stage. [WCAG reduced-motion technique](https://www.w3.org/WAI/WCAG22/Techniques/css/C39) · [Chrome animation performance guide](https://web.dev/articles/animations-guide#animate_at_the_composite_stage)

In **Optionen**, use a soft hover fill and leave space around each highlighted row. Padding inside the row keeps the label and switch clear of the highlight’s edges. [Radix menu spacing and highlights](https://github.com/radix-ui/themes/blob/main/packages/radix-ui-themes/src/components/_internal/base-menu.css)
