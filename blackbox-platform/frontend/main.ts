import "@angular/compiler";
import { Component, signal } from "@angular/core";
import { bootstrapApplication } from "@angular/platform-browser";

import { Diagrams } from "./diagrams";
import { Icon } from "./visuals";

@Component({
  imports: [Icon, Diagrams],
  host: {
    "[class.focused]": "focused()",
    "(window:keydown.escape)": "unfocus()",
  },
  selector: "app-root",
  template: ` @if (drawer()) {
      <button
        class="veil"
        aria-label="Close navigation"
        (click)="drawer.set(false)"
      ></button>
    }
    <aside [class.open]="drawer()">
      <strong
        ><svg viewBox="0 0 28 28" width="25" height="25" aria-hidden="true">
          <path fill="currentColor" d="M0 0h28v28H0z" />
          <path
            stroke="white"
            stroke-width="2.5"
            d="M6 7h7m-6 0v7m15 7h-7m6 0v-7"
          /></svg
        >BlackBox
        <button
          class="mobile"
          aria-label="Close menu"
          (click)="drawer.set(false)"
        >
          <bb-icon name="close" /></button
      ></strong>
      <button class="new" (click)="create()">
        <bb-icon name="plus" />New experiment
      </button>
      <h3>
        Recent runs <small>{{ runs().length }}</small>
      </h3>
      <div class="runlist">
        @for (r of runs(); track r.id) {
          <button
            class="run"
            [class.chosen]="id === r.id"
            (click)="select(r.id)"
          >
            <b>{{ r.arm }}</b><span
              >{{ r.title || names[r.arm]
              }}<small
                >{{ r.extended ? "Extended" : "Pilot" }} ·
                {{ r.id.slice(0, 8) }}</small
              ></span
            >
            <mark [class.good]="r.state === 'frozen'" [title]="r.state"></mark>
          </button>
        }
      </div>
      <button class="workspace" (click)="openSettings(settings)">
        <mark [class.good]="liveEnabled()"></mark> API settings ·
        {{ config()?.live ? "Live" : "Offline" }}
      </button>
    </aside>
    <dialog #settings aria-labelledby="settings-title" class="settings">
      <div class="settings-title">
        <h2 id="settings-title">API settings</h2>
        <button aria-label="Close settings" (click)="settings.close()">
          <bb-icon name="close" />
        </button>
      </div>
      @if (config(); as c) {
        <dl>
          <dt>Workspace</dt>
          <dd>{{ c.live ? "Live enabled" : "Offline demo" }}</dd>
          <dt>OpenAI key</dt>
          <dd>
            {{
              !c.live
                ? "Ignored in demo"
                : c.key_present
                  ? "Configured"
                  : "Missing"
            }}
          </dd>
          <dt>Model</dt>
          <dd>
            <code>{{ c.model }}</code>
          </dd>
          <dt>Model access</dt>
          <dd aria-live="polite">{{ access() }}</dd>
          <dt>Local budget left</dt>
          <dd>
            {{ money.format(c.budget.available_cents / 100) }} of
            {{ money.format(c.budget.limit_cents / 100) }}
          </dd>
        </dl>
        <p>
          Local estimates include pending reservations. Your OpenAI account
          balance is separate.
        </p>
        @if (!liveEnabled()) {
          <p>
            For a new reconstruction, add <code>OPENAI_API_KEY</code> to
            <code>.env.local</code> in the repository root. Stop the demo and
            start <code>./bb live</code>.
          </p>
        } @else {
          <p>
            This checks the OpenAI model listing. It sends no recordings and
            generates no tokens. Billing and inference permissions can still
            limit a run.
          </p>
          <button class="new" (click)="checkAccess()" [disabled]="checking()">
            Check model access
          </button>
        }
        <button class="refresh-settings" (click)="refreshSettings()">
          Refresh settings
        </button>
      }
    </dialog>
    <main>
      <header>
        <button
          class="mobile"
          aria-label="Open navigation"
          (click)="drawer.set(true)"
        >
          <bb-icon name="menu" />
        </button>
        <span>Experiments</span> <i>/</i>
        <code>{{ id ? id.slice(0, 8) : "New experiment" }}</code>
        @if (detail()) {
          <button
            class="focus"
            [attr.aria-pressed]="focused()"
            (click)="focused.set(!focused())"
          >
            <bb-icon [name]="focused() ? 'close' : 'focus'" />{{
              focused() ? "Exit focus" : "Focus mode"
            }}
          </button>
        }
        @if (detail()?.meta.state === "frozen") {
          <a class="export" [href]="'/api/runs/' + id + '/export'"
            ><bb-icon name="down" />Export backend</a
          >
        }
      </header>
      @if (error()) {
        <p role="alert">{{ error() }}</p>
      }
      @if (!id) {
        <section class="intro">
          <div>
            <h1>Reconstruct a backend</h1>
          </div>
        </section>
        <p>
          Choose what the investigator can observe. Each run starts with an
          empty database.
        </p>
        <form (submit)="start($event)">
          <div class="choices">
            @for (a of ["A", "B", "C"]; track a) {
              <button
                type="button"
                (click)="arm.set(a)"
                [class.picked]="a === arm()"
                [attr.aria-pressed]="a === arm()"
              >
                <b>{{ a }}</b>
                <h2>{{ names[a] }}</h2>
                {{ descriptions[a] }}
              </button>
            }
          </div>
          <article>
            <h2>Run settings</h2>
            <label
              >Experiment name<input
                name="title"
                maxlength="64"
                placeholder="Meridian pilot"
            /></label>
            <label
              >Provider<select
                #provider
                (change)="
                  live.set(provider.value === 'live');
                  local.set(provider.value === 'local');
                  extended.set(false)
                "
              >
                <option value="fixture">Offline fixture</option>
                <option value="local">Local OCR · Apple Vision</option>
                <option value="live" [disabled]="!liveEnabled()">
                  GPT-6.3 Astra {{ liveEnabled() ? "" : "· see API settings" }}
                </option>
              </select></label
            >
            @if (local()) {
              <p>
                Reads a Meridian recording on this Mac. Fits pricing formulas to
                a fixed order service. No AI calls.
              </p>
            } @else if (live()) {
              <label
                >Scenario set<select
                  name="extended"
                  #suite
                  (change)="extended.set(suite.value === 'true')"
                >
                  <option value="false">Pilot · 40 scenarios</option>
                  <option value="true">Extended · 150 scenarios</option>
                </select></label
              >
              <label
                >Recording analysis<select name="sampled">
                  <option value="true">Sampled frames and audio</option>
                  <option value="false">Hosted video reads</option>
                </select></label
              >
              <p>
                Use the same settings for A, B and C. Sampling can miss brief
                changes. Hosted video requires a $17.34 reservation per read.
              </p>
              @if (budget(); as b) {
                <p>
                  Local allowance remaining after reservations USD
                  {{ (b.available_cents / 100).toFixed(2) }}. Provider credit is
                  separate.
                </p>
              }

              <label
                >Budget in US cents<input
                  type="number"
                  name="budget"
                  required
                  min="1"
              /></label>
              <label
                ><input name="approved" type="checkbox" value="true" required />
                I approve sending these synthetic inputs to OpenAI.</label
              >
            } @else {
              <p>
                Uses a fixed test service with incomplete pricing. No uploads or
                AI calls. The score checks the evaluator only.
              </p>
            }
            @if ((local() || live()) && arm() !== "A") {
              @if (!extended()) {
                <label
                  ><input
                    type="checkbox"
                    name="sample"
                    value="true"
                    [checked]="sample()"
                    (change)="sample.set(!sample())"
                  />
                  Use the included Meridian pilot recording</label
                >
              }
              @if (extended() || !sample()) {
                <label
                  >Walkthrough<input
                    type="file"
                    name="video"
                    required
                    accept=".mp4,.mov,.webm"
                /></label>
              }
            }
            <button class="new" [disabled]="busy()">Start run　→</button>
          </article>
        </form>
      } @else if (detail(); as d) {
        <section class="overview">
          <div>
            <h1>{{ d.meta.title || names[d.meta.arm] }}</h1>
            <div class="meta">
              <span
                >{{ d.meta.extended ? "Extended" : "Pilot" }} · Arm
                {{ d.meta.arm }}</span
              >
              <span>{{
                d.meta.provider === "live"
                  ? "GPT-6.3 Astra"
                  : d.meta.provider === "local"
                    ? "Local OCR"
                    : "Offline fixture"
              }}</span>
              <em>{{ d.meta.state }}</em>
              @if (d.meta.replay) {
                <span>Archived replay</span>
              }
              @if (d.meta.sampled) {
                <span>Sampled</span>
              }
            </div>
          </div>
          @if (d.scores[0]; as score) {
            <button
              class="score"
              (click)="tab.set('Results')"
              title="View results"
            >
              <b>{{ percent(score) }}%</b>
              <small
                >{{ score.passed }} of {{ score.total }} checks passed</small
              >
            </button>
          }
        </section>
        <nav>
          @for (t of tabs; track t) {
            <button
              [attr.aria-pressed]="tab() === t"
              [class.selected]="tab() === t"
              (click)="tab.set(t)"
            >
              {{ t }}
              @if (t === "Rules" || t === "Evidence") {
                <small aria-hidden="true">{{
                  t === "Rules" ? d.spec.rules?.length || 0 : d.events.length
                }}</small>
              }
            </button>
          }
        </nav>
        @if (d.meta.state === "credit-exhausted") {
          <article>
            <h2>Run paused</h2>
            <p>
              OpenAI reported no available API credit. Your progress is saved.
              Resume once credit is available. The local testing limit still
              applies.
            </p>
          </article>
        }
        @if (d.meta.state === "awaiting-evidence") {
          <article>
            <h2>Additional evidence requested</h2>
            @for (q of d.spec.questions; track $index) {
              <p>{{ q.instructions }}</p>
            }
          </article>
        }
        @if (tab() === "Evidence") {
          <div class="grid">
            <article class="timeline">
              <h2>
                Timeline
                <small>{{ filtered(d).length }}</small>
              </h2>
              <div class="filters">
                <select
                  aria-label="Filter by recording"
                  [value]="clip()"
                  (change)="filterClip($any($event.target).value)"
                >
                  <option value="">All recordings</option>
                  @for (n of sources(d); track n) {
                    <option [value]="n" [selected]="clip() === n.toString()">
                      {{ n ? "Follow-up " + n : "Initial" }}
                    </option>
                  }
                </select>
              </div>
              <div class="events">
                @for (e of filtered(d); track e.id) {
                  <button
                    class="event"
                    [class.chosen]="event()?.id === e.id"
                    (click)="seek(e)"
                  >
                    <small>{{ timecode(e) }}</small><span>{{ e.action }}</span>
                  </button>
                } @empty {
                  <p>No recorded events.</p>
                }
              </div>
            </article>
            <article class="viewer">
              <h2>
                {{ event()?.action || "Recording" }}
                <small>{{ event() ? timecode(event()) : "" }}</small>
              </h2>
              @if (event(); as e) {
                @if (e.after.subtotal != null) {
                  <div class="quote">
                    @for (k of amounts; track k) {
                      <div>
                        <small>{{ k }}</small><b>{{ value(k, e.after[k]) }}</b>
                        @if (delta(e, k); as difference) {
                          <span>{{ difference }}</span>
                        }
                      </div>
                    }
                  </div>
                }
              }
              @if (d.sources) {
                <video
                  (loadedmetadata)="position($event.target)"
                  playsinline
                  controls
                  [src]="'/api/runs/' + id + '/video/' + (event()?.source || 0)"
                ></video>
              }
              @if (event(); as e) {
                <h2 class="obs">
                  State changes <small>{{ e.screen }}</small>
                </h2>
                <div class="fact labels">
                  <span>Field</span><span>Before</span><i></i><span>After</span>
                </div>
                @for (k of fields(e); track k) {
                  @if (k !== "visible") {
                    <div
                      class="fact"
                      [class.changed]="e.before[k] !== e.after[k]"
                    >
                      <span>{{ k }}</span><span>{{
                        value(k, e.before[k])
                      }}</span
                      ><bb-icon name="arrow" />
                      <b>{{ value(k, e.after[k]) }}</b>
                    </div>
                  }
                }
                <details>
                  <summary>Observation details</summary>
                  <pre>{{ format(e) }}</pre>
                </details>
              } @else {
                <p>Select an event to inspect the state change.</p>
              }
            </article>
          </div>
        }
        @if (tab() === "Rules") {
          <label class="search"
            ><bb-icon name="search" /><input
              type="search"
              placeholder="Find a rule by ID or keyword"
              aria-label="Search rules"
              [value]="query()"
              (input)="query.set($any($event.target).value)"
          /></label>
          @for (r of rules(d); track r.id) {
            <article>
              <h3>
                <code>{{ r.id }}</code> {{ r.status }} · {{ r.scope }}
              </h3>
              <h2>{{ r.predicate }} → {{ r.effect }}</h2>
              <p>{{ r.assumption }}</p>
              @for (ref of r.evidence.concat(r.conflicts); track $index) {
                <button class="chip" (click)="link(ref)">
                  ↗ {{ timecode(find(ref)) }}
                </button>
              }
              <details>
                <summary>Alternatives and checks</summary>
                <pre>{{ format(r) }}</pre>
              </details>
            </article>
          } @empty {
            <p>No matching rules.</p>
          }
          <details>
            <summary>Changes in this revision</summary>
            <pre>{{ format(d.changes) }}</pre>
          </details>
        }
        @if (tab() === "Model") {
          @if (d.meta.state === "frozen") {
            <bb-diagrams [detail]="d" (evidence)="link($event)" />
          } @else {
            <p>
              Diagrams are available after the backend is verified and frozen.
            </p>
          }
          <h2>Inferred model</h2>
          <article>
            <h2>Proposed relationships</h2>
            @for (n of d.spec.entities; track n.name) {
              <div class="rel">
                <button class="chip" (click)="node.set(n)">{{ n.name }}</button>
                → {{ n.relationships.join(", ") || "No outgoing links" }}
              </div>
            }
            @if (node()) {
              <pre>{{ format(node()) }}</pre>
            }
          </article>
          @for (t of d.spec.transitions; track $index) {
            <article>
              <h3>{{ t.entity }}</h3>
              <h2>
                {{ t.preconditions.join(", ") }} → {{ t.action }} →
                {{ t.outcome }}
              </h2>
              <p>{{ t.effects.join(", ") }}</p>
            </article>
          }
        }
        @if (tab() === "Source") {
          @for (file of keys(d.files); track file) {
            <details>
              <summary>{{ file }}</summary>
              <pre>{{ d.files[file] }}</pre>
            </details>
          } @empty {
            <p>Files appear after verification and freeze.</p>
          }
        }
        @if (tab() === "Results") {
          @for (summary of d.scores; track $index) {
            <article>
              <h2>
                Frozen comparison ·
                {{ summary.total }} scenarios
              </h2>
              @for (arm of keys(summary.arms); track arm) {
                <div class="bar" [class.primary]="arm === d.meta.arm">
                  <span>{{ names[arm] }}</span><progress
                    [value]="summary.arms[arm]"
                    [max]="summary.total"
                  ></progress
                  ><b>{{ summary.arms[arm] }} / {{ summary.total }}</b>
                </div>
              }
            </article>
            <article>
              <h2>Arm {{ d.meta.arm }} by category</h2>
              @for (group of keys(summary.group); track group) {
                <div class="bar">
                  <span>{{ group }}</span><progress
                    [value]="summary.group[group][0]"
                    [max]="summary.group[group][1]"
                  ></progress
                  ><b
                    >{{ summary.group[group][0] }} /
                    {{ summary.group[group][1] }}</b
                  >
                </div>
              }
            </article>
            <h2>First difference in each failed case</h2>
            @for (k of keys(summary.first_divergences); track k) {
              <details>
                <summary>
                  {{ k }} · {{ summary.first_divergences[k].rule }}
                </summary>
                @for (
                  row of diff(summary.first_divergences[k]);
                  track row.field
                ) {
                  <div class="fact">
                    <span>{{ row.field }}</span><span
                      >Expected {{ row.expected }}</span
                    >→<b>{{ row.actual }}</b>
                  </div>
                }
                <details>
                  <summary>Show transaction and responses</summary>
                  <pre>{{ format(summary.first_divergences[k]) }}</pre>
                </details>
              </details>
            }
          } @empty {
            <p>
              Scores appear here after the independent evaluator compares three
              frozen exports.
            </p>
          }
        }
        @if (tab() === "Run log") {
          <dl>
            <dt>Elapsed</dt>
            <dd>{{ elapsed(d.meta) }}</dd>
            <dt>Estimated cost</dt>
            <dd>
              {{ "$" + (d.meta.spent / 100).toFixed(2) }}
              @if (d.meta.limits.cents) {
                of {{ "$" + d.meta.limits.cents / 100 }}
              }
            </dd>
            <dt>Follow-ups</dt>
            <dd>{{ d.meta.revision || 0 }}</dd>
          </dl>
          <article>
            @for (line of log(); track $index) {
              <p>{{ line }}</p>
            }
            <pre>{{ format(d.meta) }}</pre>
          </article>
        }
        <footer>
          @if (d.active) {
            <button (click)="act('cancel')">Cancel run</button>
          } @else {
            @if (d.meta.state !== "frozen") {
              <form (submit)="restart($event)">
                @if (d.meta.state === "awaiting-evidence") {
                  <input type="file" name="video" />
                  <label
                    ><input name="finish" type="checkbox" value="true" /> Finish
                    with available evidence</label
                  >
                }
                @if (d.meta.provider === "live") {
                  <label
                    ><input
                      type="checkbox"
                      name="approved"
                      required
                      value="true"
                    />Approve remote processing</label
                  >
                }
                <button>Resume run</button>
              </form>
            }
            <button (click)="remove()">Delete run</button>
          }
        </footer>
      }
    </main>`,
})
class App {
  focused = signal(false);
  unfocus() {
    this.drawer.set(false);
    this.focused.set(false);
  }
  amounts = ["subtotal", "discount", "tax", "total"];
  delta(e: any, k: string) {
    const a = e.before[k],
      b = e.after[k];
    if (typeof a !== "number" || typeof b !== "number" || a === b) return "";
    return (b > a ? "+" : "−") + this.value(k, Math.abs(b - a));
  }
  filterClip(source: string) {
    this.clip.set(source);
    const first = this.filtered(this.detail())[0];
    if (first) this.seek(first);
  }
  drawer = signal(false);
  query = signal("");
  clip = signal("");
  percent = (score: any) =>
    Math.round((score.passed * 1000) / score.total) / 10;
  sources = (d: any) => [
    ...new Set<number>(d.events.map((e: any) => e.source || 0)),
  ];
  filtered = (d: any) =>
    d.events.filter(
      (e: any) => !this.clip() || String(e.source || 0) === this.clip(),
    );
  rules(d: any) {
    const rules = d.spec.rules || [];
    const term = this.query().trim().toLowerCase();
    if (!term) return rules;
    const exact = rules.find((r: any) => r.id.toLowerCase() === term);
    if (exact) return [exact];
    return rules.filter((r: any) =>
      [r.id, r.scope, r.status, r.predicate, r.effect, r.assumption]
        .join(" ")
        .toLowerCase()
        .includes(term),
    );
  }
  fields(e: any) {
    const rank = (key: string) => {
      const i = this.amounts.indexOf(key);
      return i < 0 ? this.amounts.length : i;
    };
    return Object.keys(e.after).sort((a, b) => rank(a) - rank(b));
  }

  names: any = { A: "Brief only", B: "Observation", C: "Investigation" };
  descriptions: any = {
    A: "Use the task description alone.",
    B: "Include a recorded walkthrough.",
    C: "Allow targeted follow-up clips.",
  };
  runs = signal<any[]>([]);
  detail = signal<any>(null);
  node = signal<any>(null);
  event = signal<any>(null);
  arm = signal("B");
  local = signal(false);
  live = signal(false);
  liveEnabled = signal(false);
  extended = signal(false);
  sample = signal(true);
  config = signal<any>(null);
  access = signal("Not checked");
  checking = signal(false);
  openSettings(dialog: HTMLDialogElement) {
    this.drawer.set(false);
    dialog.showModal();
    this.refreshSettings();
  }
  async refreshSettings() {
    this.access.set("Not checked");
    const config = await (await fetch("/api/config")).json();
    this.config.set(config);
    this.liveEnabled.set(config.live && config.key_present);
    this.budget.set(config.budget);
    return config;
  }
  async checkAccess() {
    this.checking.set(true);
    this.access.set("Checking…");
    try {
      const res = await fetch("/api/config/check", {
        method: "POST",
        headers: { "X-BlackBox": "local" },
      });
      const data = await res.json();
      this.access.set(data.status || data.detail || "Check failed");
    } catch {
      this.access.set("Check failed. Is the server running?");
    } finally {
      this.checking.set(false);
    }
  }
  error = signal("");
  busy = signal(false);
  log = signal<string[]>([]);
  id = "";
  stream?: EventSource;
  tabs = ["Evidence", "Rules", "Model", "Source", "Results", "Run log"];
  tab = signal("Evidence");
  keys = Object.keys;
  format = (v: any) => JSON.stringify(v, null, 2);
  elapsed = (m: any) =>
    this.duration(Math.round(m.elapsed_seconds ?? m.updated - m.started));
  duration = (s: number) =>
    (s >= 60 ? Math.floor(s / 60) + "m " : "") + (s % 60) + "s";
  budget = signal<any>(null);
  constructor() {
    this.list().then(() => {
      const key = location.hash.slice(1) || this.config()?.candidate;
      if (/^[a-f0-9]{32}$/.test(key)) this.select(key);
    });
  }
  async list() {
    await this.refreshSettings();
    this.runs.set(await (await fetch("/api/runs")).json());
  }
  async refresh(id: string) {
    const res = await fetch("/api/runs/" + id);
    if (!res.ok) {
      if (this.id === id) {
        this.create();
        this.error.set("Run unavailable");
      }
      return;
    }
    const data = await res.json();
    if (id === this.id) {
      this.detail.set(data);
      if (!this.event() && data.events.length) this.event.set(data.events[0]);
    }
  }
  select(id: string) {
    this.create();
    this.id = id;
    location.hash = id;
    this.refresh(id);
    const s = (this.stream = new EventSource("/api/runs/" + id + "/events"));
    s.onmessage = (e) => {
      this.log.update((v) => [...v, JSON.parse(e.data).join(" ")]);
      this.refresh(id);
    };
    s.addEventListener("settled", () => {
      s.close();
      this.refresh(id);
      this.list();
    });
  }
  create() {
    this.unfocus();
    this.clip.set("");
    this.query.set("");
    window.scrollTo(0, 0);
    this.stream?.close();
    this.id = "";
    location.hash = "";
    this.extended.set(false);
    this.live.set(false);
    this.local.set(false);
    this.error.set("");
    this.tab.set("Evidence");
    this.log.set([]);
    this.node.set(null);
    this.detail.set(null);
    this.event.set(null);
  }
  async post(url: string, body?: FormData, method = "POST") {
    this.busy.set(true);
    this.error.set("");
    try {
      const response = await fetch("/api/runs" + url, {
        method,
        body,
        headers: { "X-BlackBox": "local" },
      });
      const data = await response.json();
      if (!response.ok)
        throw Error(
          typeof data.detail === "string"
            ? data.detail
            : "Check the run settings",
        );
      if (data.id) this.select(data.id);
      await this.list();
      return true;
    } catch (e) {
      this.error.set(String(e));
      return false;
    } finally {
      this.busy.set(false);
    }
  }
  start(e: SubmitEvent) {
    e.preventDefault();
    const f = new FormData(e.target as HTMLFormElement);
    f.set("arm", this.arm());
    f.set("local", String(this.local()));
    f.set("live", String(this.live()));
    this.post("", f);
  }
  restart(e: SubmitEvent) {
    e.preventDefault();
    const f = new FormData(e.target as HTMLFormElement);
    if (!(f.get("video") as File)?.size) f.delete("video");
    this.post("/" + this.id + "/resume", f);
  }
  act(action: string) {
    this.post("/" + this.id + "/" + action);
  }
  async remove() {
    if (
      confirm("Delete this run and its local export?") &&
      (await this.post("/" + this.id, undefined, "DELETE"))
    )
      this.create();
  }
  money = new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
  });
  value(k: string, n: any) {
    if (n === undefined) return "—";
    return [...this.amounts, "price", "confirmed-sales"].includes(k) &&
      typeof n === "number"
      ? this.money.format(n / 100)
      : String(n);
  }
  find(id: string) {
    return this.detail().events.find((event: any) => event.id === id);
  }
  timecode(e: any) {
    if (!e) return "Unlinked";
    const t = Math.floor(e.start_ms / 1000);
    return (
      (e.source ? "Follow-up " + e.source : "Initial") +
      " · " +
      Math.floor(t / 60) +
      ":" +
      String(t % 60).padStart(2, "0")
    );
  }
  diff(record: any) {
    const rows: any[] = [];
    const visit = (a: any, b: any, path: string) => {
      if (a === b || rows.length >= 10) return;
      if (a && b && typeof a === "object" && typeof b === "object") {
        for (const k of new Set([...Object.keys(a), ...Object.keys(b)]))
          visit(a[k], b[k], path ? path + "." + k : k);
      } else
        rows.push({
          field: path || "Response",
          expected: a === undefined ? "missing" : JSON.stringify(a),
          actual: b === undefined ? "missing" : JSON.stringify(b),
        });
    };
    visit(record.expected, record.actual, "");
    return rows;
  }
  link(id: string) {
    const e = this.detail().events.find((v: any) => v.id === id);
    if (e) {
      this.clip.set("");
      this.seek(e);
      window.scrollTo(0, 0);
    }
  }
  position(v: HTMLVideoElement) {
    const e = this.event();
    if (!v.readyState || !e) return;
    v.pause();
    v.currentTime =
      (e.start_ms + Math.min(900, (e.end_ms - e.start_ms) / 2)) / 1000;
  }
  seek(e: any) {
    this.event.set(e);
    this.tab.set("Evidence");
    requestAnimationFrame(() => {
      const v = document.querySelector("video");
      const row = document.querySelector<HTMLElement>(".event.chosen");
      const list = row?.parentElement;
      if (row && list) {
        const top =
          row.getBoundingClientRect().top - list.getBoundingClientRect().top;
        if (top < 0 || top + row.offsetHeight > list.clientHeight)
          list.scrollTop += top - list.clientHeight / 2 + row.offsetHeight / 2;
      }
      if (v) this.position(v);
    });
  }
}
bootstrapApplication(App);
