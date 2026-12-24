import { Component, Input } from "@angular/core";

const paths: Record<string, string> = {
  plus: "M12 5v14M5 12h14",
  arrow: "M5 12h14m-6-6 6 6-6 6",
  down: "M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5",
  menu: "M3 5h18M3 12h18M3 19h18",
  search: "M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0Zm-2 5 6 6",
  lab: "M3 4h18v16H3zM9 4v16",
  Evidence: "M2 12Q12-3 22 12 12 27 2 12ZM15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0Z",
  Rules: "M4 6h16M4 12h16M4 18h16M8 4v4m8 2v4m-7 2v4",
  Model: "m12 2 10 5.5v10L12 23 2 17.5v-10ZM2 7.5 12 13l10-5.5M12 13v10",
  Source: "m7 7-5 5 5 5m10-10 5 5-5 5M14 4l-4 16",
  Results: "M4 20v-7m7 7V4m7 16V9",
  "Run log": "M3 5h18v14H3zM7 9l3 3-3 3m6 0h4",
  pulse: "M2 12h5l3-9 4 18 3-9h5",
  time: "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM12 7v5l3 2",
  clips: "M3 4h13v12H3zM8 8l4 2-4 2zM7 20h13V8",
  coin: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0ZM15 8h-4a2 2 0 0 0 0 4h2a2 2 0 0 1 0 4H9m3-10v2m0 8v2",
  layers: "m2 7 10-5 10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5",
  video: "M2 5h14v14H2zM16 10l6-4v12l-6-4",
  spark: "M10 3Q10 12 2 12q8 0 8 9 0-9 8-9-8 0-8-9ZM19 2v6m-3-3h6",
  check: "m5 12 4 4 10-10",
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

@Component({
  selector: "bb-core",
  host: { "aria-hidden": "true" },
  template: `<svg viewBox="0 0 520 160" fill="none">
    <defs>
      <linearGradient id="beam">
        <stop stop-color="#7950ff" stop-opacity="0" />
        <stop offset=".5" stop-color="#bc99ff" />
        <stop offset="1" stop-color="#6531fb" stop-opacity="0" />
      </linearGradient>
      <linearGradient id="face" x2=".88" y2=".6">
        <stop stop-color="#4525ae" />
        <stop offset=".55" stop-color="#8b63fc" stop-opacity=".6" />
        <stop offset="1" stop-color="#b4a3ff" />
      </linearGradient>
      <linearGradient id="edge">
        <stop stop-color="#8254ff" />
        <stop offset=".49" stop-color="#31128e" />
        <stop offset=".51" stop-color="#c5aaff" />
        <stop offset="1" stop-color="#673bff" />
      </linearGradient>
      <pattern id="mesh" width="40" height="20" patternUnits="userSpaceOnUse">
        <path
          d="M0 0 40 20M0 20 40 0"
          stroke="#a89aff"
          stroke-opacity=".23"
          stroke-width=".6"
        />
      </pattern>
      <pattern id="pixels" width="6" height="6" patternUnits="userSpaceOnUse">
        <circle cx="3" cy="3" r=".8" fill="#e9dfff" />
      </pattern>
    </defs>
    <path d="M0 0h520v160H0z" fill="url(#mesh)" />
    @for (i of lines; track i) {
      <path
        [attr.d]="
          'M0 ' +
          i * 16 +
          ' H145 l80 ' +
          (80 - i * 16) +
          ' H295 l80 ' +
          (i * 16 - 80) +
          ' H520'
        "
        stroke="url(#beam)"
        stroke-width=".9"
        opacity=".65"
      />
      <circle
        [attr.cx]="95 + ((i * 37) % 93)"
        [attr.cy]="i * 16"
        r="1.6"
        fill="#ac94ff"
      />
      <circle
        [attr.cx]="345 + ((i * 73) % 110)"
        [attr.cy]="i * 16"
        r="1.6"
        fill="#e0cbff"
      />
    }
    <g class="float">
      @for (y of [108, 89, 70, 51]; track y) {
        <g [attr.transform]="'translate(260 ' + y + ')'">
          <path
            d="M-67 0 0 32 67 0v7L0 40-67 7Z"
            fill="url(#edge)"
            stroke="#ac8aff"
          />
          <path
            d="M-67 0 0-33 67 0 0 33Z"
            fill="url(#face)"
            stroke="#e1d5ff"
            stroke-width="1.3"
          />
          <path d="M-60 0 0-29 60 0 0 29Z" fill="url(#pixels)" opacity=".55" />
          <path d="M-42 0 0-20 42 0 0 20Z" stroke="#f4ecff" opacity=".8" />
          <path d="M-27 0 0-13 27 0 0 13Z" fill="#f6efff" class="light" />
        </g>
      }
    </g>
  </svg>`,
})
export class Core {
  lines = Array.from({ length: 11 }, (_, i) => i);
}
