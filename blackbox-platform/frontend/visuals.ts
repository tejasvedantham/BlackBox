import { Component, Input } from "@angular/core";

const paths: Record<string, string> = {
  plus: "M12 5v14M5 12h14",
  arrow: "M5 12h14m-6-6 6 6-6 6",
  down: "M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5",
  menu: "M3 5h18M3 12h18M3 19h18",
  search: "M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0Zm-2 5 6 6",
  close: "M5 5l14 14M5 19 19 5",
  focus: "M8 3H3v5m13-5h5v5M3 16v5h5m8 0h5v-5M8 12h8",
};
@Component({
  selector: "bb-icon",
  host: { "aria-hidden": "true" },
  template: `<svg
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="1.7"
    stroke-linecap="round"
    stroke-linejoin="round"
  >
    <path [attr.d]="paths[name]" />
  </svg>`,
})
export class Icon {
  @Input() name = "";
  paths = paths;
}
