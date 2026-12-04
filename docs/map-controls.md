# Map controls and discovery

## Ebenen

Place **Ebenen** next to the zoom buttons in the lower-left map toolbar. Its popover lets visitors show place names, show sights and pause or resume animation while keeping their camera position and directory selection. Google Maps also labels its lower-left desktop control **Ebenen** and uses it to show details such as cycle routes. Apple uses **Kartenansicht** for choosing a map mode, such as driving or satellite imagery. The atlas switches act independently, which makes **Ebenen** a closer fit. [Google Maps desktop help](https://support.google.com/maps/answer/3092439?co=GENIE.Platform%3DDesktop&hl=de) · [Apple Maps iPhone guide](https://support.apple.com/de-de/guide/iphone/-iph10d7bdf26/ios)

## Entdecken

The **Entdecken** button opens the guide. Its **Szenen** heading sits above the scene list. Selecting a place marker on the map opens its details under **Entdecken**. **Zu den Szenen** returns to the list and moves keyboard focus to its heading.

## Press and toggle feedback

Use `:active` to acknowledge a mouse press or a touchscreen tap on a zoom button. In a Chromium mobile-emulation check, the active state appeared as the tap completed. Gate optional hover styling with `(hover: hover)` and preserve the keyboard focus outline. [CSS activation and focus selectors](https://www.w3.org/TR/selectors-4/#the-active-pseudo) · [CSS hover capability](https://www.w3.org/TR/mediaqueries-4/#hover)

After release, the position of each **Ebenen** switch thumb should reflect its `aria-checked` value. For scene buttons that follow a moving vehicle, style the tracking state from `aria-pressed`. These attributes also communicate the current state to assistive technology. [ARIA switch pattern](https://www.w3.org/WAI/ARIA/apg/patterns/switch/) · [ARIA button pattern](https://www.w3.org/WAI/ARIA/apg/patterns/button/)

With reduced motion enabled, show the final thumb position immediately and use a static press cue. When animating an icon or thumb, prefer `transform` for movement and `opacity` for fades. Both can run at the compositing stage. [WCAG reduced-motion technique](https://www.w3.org/WAI/WCAG22/Techniques/css/C39) · [Chrome animation performance guide](https://web.dev/articles/animations-guide#animate_at_the_composite_stage)

In **Ebenen**, use a soft hover fill and leave space around each highlighted row. Padding inside the row keeps the label and switch clear of the highlight’s edges. [Radix menu spacing and highlights](https://github.com/radix-ui/themes/blob/main/packages/radix-ui-themes/src/components/_internal/base-menu.css)
