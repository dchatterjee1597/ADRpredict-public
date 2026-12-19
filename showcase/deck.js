"use strict";
const {
  counts: c,
  reference,
  splits,
  coefficients,
  curves,
  decisions,
  profiles,
} = window.ADR_DATA;
const $ = (id) => document.getElementById(id);
const f = (v) => (v == null ? "—" : v.toFixed(3));
const pct = (n) => (100 * n).toFixed(1) + "%";
const mean = (values) => values.reduce((a, b) => a + b, 0) / values.length;
const number = (n) => n.toLocaleString("en-GB");
const sign = (n) => (n > 0 ? "+" : "") + f(n);
const names = {
  LogisticRegression: "Logistic regression",
  LinearSVC: "Linear SVM",
  TargetCount: "Target count",
  AlwaysPositive: "Always positive",
};
const models = Object.keys(names);
const terms = Object.keys(curves);
const original = splits.filter((r) => r.seed === 1337 && r.design === "random");
const table = (
  head,
  rows,
) => `<table><thead><tr>${head.map((h) => `<th scope="col">${h}</th>`).join("")}</tr></thead>
  <tbody>${rows.map(([name, ...cells]) => `<tr><th scope="row">${name}</th>${cells.map((x) => `<td>${x}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
const bind = (id, fn) => $(id).addEventListener("change", fn);
const options = (id, values, title) =>
  values.forEach((v) => $(id).add(new Option(title(v), v)));
const choice = (i, current, text) =>
  `<button data-i="${i}" aria-pressed="${i === current}">${text}</button>`;
function interactive(id, draw, initial = 0) {
  draw(initial);
  $(id).onclick = (event) => {
    const el = event.target.closest("[data-i]");
    if (!el) return;
    const index = Number(el.dataset.i);
    draw(index);
    $(id).querySelector(`[data-i="${index}"]`).focus({ preventScroll: true });
  };
}

const questions = ["Nausea", "Diarrhoea"].map((term) =>
  reference.find((r) => r.term === term && r.model === models[0]),
);
function quiz(selected) {
  const reveal = selected !== -1;
  $("quiz").innerHTML = questions
    .map((r, i) =>
      choice(
        i,
        selected,
        `
    <span>${r.term}</span><strong>${f(r.ap)}</strong>
    <span class="track"><i style="width:${pct(r.ap)}"></i>${reveal ? `<b style="width:${pct(r.prevalence)}"></b>` : ""}</span>
    ${reveal ? `<span>Baseline ${f(r.prevalence)}</span><em>${sign(r.gain)}</em>` : ""}`,
      ),
    )
    .join("");
  $("answer").textContent = reveal
    ? (selected === 1 ? "Yes. " : "Nausea has higher average precision. ") +
      "Diarrhoea gains more once we subtract the share of test drugs with each reaction."
    : "";
}
interactive("quiz", quiz, -1);

const stages = [
  [
    c.keys,
    "SIDER identifiers",
    "Starting records",
    `${number(c.source_rows)} rows contain repeated names and different levels of terminology. We group events by their flat drug identifier and use preferred terms for the ten outcomes.`,
  ],
  [
    c.matched,
    "Name matches",
    `${pct(c.matched / c.keys)} coverage`,
    `${c.keys - c.matched} identifiers lack a unique match. We check only drug names in the interaction table and exclude ambiguous matches (${c.ambiguous} here).`,
  ],
  [
    c.drugs,
    "Distinct drugs",
    `${c.merged} drugs have multiple keys`,
    `Combining their records accounts for the remaining difference of ${c.matched - c.drugs}. Every resulting drug has target data. The original split uses ${original[0].n_train} for training and ${original[0].n_test} for testing.`,
  ],
];
interactive(
  "funnel",
  (selected) => {
    $("funnel").innerHTML = stages
      .map(([n, label], i) =>
        choice(
          i,
          selected,
          `<strong>${number(n)}</strong> ${label}<i style="width:${pct(n / c.keys)}"></i>`,
        ),
      )
      .join("");
    $("join").innerHTML =
      `<h3>${stages[selected][2]}</h3><p>${stages[selected][3]}</p>`;
  },
  2,
);

const matrix = [
  [1, 0, 1, 0, 0],
  [0, 1, 1, 0, 0],
  [1, 0, 0, 1, 1],
];
interactive("grid", (selected) => {
  $("grid").innerHTML = table(
    ["Drug", "A", "B", "C", "D", "E"],
    matrix.map((row, i) => [
      choice(i, selected, "0" + (i + 1)),
      ...row.map((v) => `<span class="bit b${v}">${v}</span>`),
    ]),
  );
  const row = matrix[selected];
  $("feature").innerHTML =
    `<h3>Drug 0${selected + 1} has ${row.reduce((a, b) => a + b)} targets</h3>
    <p>The model sees ${row.flatMap((v, i) => (v ? "ABCDE"[i] : [])).join(", ")}. The count alone cannot distinguish drugs 01 and 02.</p>
    <p><strong>Example outcome for nausea</strong><br>${selected === 1 ? "0 means the database has no record. The drug might still cause nausea." : "1 means the database lists nausea for this drug."}</p>`;
});
$("dims").textContent =
  `In the study, ${number(c.feature_rows)} DrugCentral drugs define ${number(c.targets)} target columns. The ${c.drugs} matched drugs use ${number(c.active)} of them.`;

const descriptions = {
  f1: "F1 balances precision and recall at a chosen threshold. Always positive beats both trained models on all ten reactions.",
  roc: "ROC-AUC measures how often a recorded positive outranks an unrecorded pair, giving half credit for ties. Always positive scores 0.5.",
  ap: "Average precision (AP) weights precision by the increase in recall at each threshold. Frequent outcomes start from a high baseline.",
  gain: "AP gain measures the improvement over test prevalence. Logistic regression gains about six percentage points on average.",
};
const labels = { f1: "F1", roc: "ROC-AUC", ap: "AP", gain: "AP gain" };
interactive("comparison", (i) => {
  const key = Object.keys(labels)[i];
  $("comparison").innerHTML = table(
    ["Method", ...Object.values(labels).map((v, j) => choice(j, i, v))],
    models.map((model) => {
      const r = original.find((v) => v.model === model);
      return [
        names[model],
        ...Object.keys(labels).map((k) =>
          k === key && r[k] != null
            ? `<span class="meter" style="--length:${pct(r[k] / (key === "gain" ? 0.1 : 1))}">${f(r[k])}</span>`
            : f(r[k]),
        ),
      ];
    }),
  );
  $("explain").textContent = descriptions[key];
});

options("model", models, (m) => names[m]);
options("fit", models.slice(0, 2), (m) => names[m]);
options("example", terms, (t) => t);
$("example").value = "Diarrhoea";
let term = "Diarrhoea";
const series = ["#7630da", "#007c4b", "#d31664", "#0057de"];
function outcomes() {
  const model = $("model").value,
    sort = $("sort").value,
    type = $("curve").value;
  $("plot").style.setProperty("--series", series[(models.indexOf(model)+terms.indexOf(term)) % series.length]);
  const rows = reference
    .filter((r) => r.model === model)
    .sort((a, b) => b[sort] - a[sort]);
  $("rank").innerHTML = table(
    ["Reaction", "Prev.", "AP", "Gain", "ROC-AUC"],
    rows.map((r) => [
      choice(terms.indexOf(r.term), terms.indexOf(term), r.term),
      ...["prevalence", "ap", "gain", "roc"].map((k) => {
        const v = k === "gain" ? sign(r[k]) : f(r[k]);
        return k === sort ? `<strong>${v}</strong>` : v;
      }),
    ]),
  );
  const r = rows.find((row) => row.term === term),
    pr = type === "pr";
  const points = curves[term][model][type];
  const path = points
    .map(([x, y], i) =>
      !i
        ? `M${x * 340} ${(1 - y) * 200}`
        : pr
          ? `H${x * 340} V${(1 - y) * 200}`
          : `L${x * 340} ${(1 - y) * 200}`,
    )
    .join(" ");
  const yLabel = pr ? "Precision" : "True positive rate";
  const xLabel = pr ? "Recall" : "False positive rate";
  $("plot").innerHTML = `<h3>${term}</h3>
    <svg viewBox="-61 -18 418 270" role="img" aria-label="${term}, ${yLabel} versus ${xLabel}">
      ${[0, 0.25, 0.5, 0.75, 1]
        .map(
          (
            n,
          ) => `<path class="gridline" d="M0 ${200 * n}h340 M${340 * n} 0v200"/>
      <text x="-9" y="${n * 200 + 5}" text-anchor="end">${1 - n}</text><text x="${340 * n}" y="221">${n}</text>`,
        )
        .join("")}
      <path class="guide" d="M0 ${pr ? (1 - r.prevalence) * 200 : 200} L340 ${pr ? (1 - r.prevalence) * 200 : 0}"/>
      <rect class="plot-frame" width="340" height="200"/><path class="trace" d="${path}"/>
      <text x="170" y="245">${xLabel}</text><text transform="translate(-46,100) rotate(-90)">${yLabel}</text>
    </svg><p class="note">${pr ? "AP " + f(r.ap) + " against " + f(r.prevalence) + " prevalence" : "ROC-AUC " + f(r.roc) + " against 0.500 chance"}</p>`;
}
interactive(
  "rank",
  (i) => {
    term = terms[i];
    outcomes();
  },
  terms.indexOf(term),
);
["model", "sort", "curve"].forEach((id) => bind(id, outcomes));

function repeated() {
  const design = $("design").value,
    model = $("fit").value,
    key = $("metric").value;
  $("pairs").style.setProperty("--series", series[models.indexOf(model) + (key==="roc"?0:2)]);
  const group = splits.filter((r) => r.design === design);
  const pairs = group
    .filter((r) => r.model === model)
    .map((r) => [
      r,
      group.find((b) => b.seed === r.seed && b.model === "TargetCount"),
    ]);
  const wins = pairs.filter(([a, b]) => a[key] > b[key]).length;
  const low = key === "roc" ? 0.45 : -0.05,
    high = key === "roc" ? 0.75 : 0.15;
  const position = (v) => (300 * (high - v)) / (high - low);
  const result = (i) => f(mean(pairs.map((p) => p[i][key])));
  $("pairs").innerHTML =
    `<div class="legend"><span>${names[model]}</span> <span>Target count</span></div>
    <svg viewBox="-53 -12 664 352" role="img" aria-label="Paired ${labels[key]} by seed. Exact values below.">
      <rect class="plot-frame" width="600" height="300"/>
      ${Array.from({ length: key === "roc" ? 7 : 5 }, (_, i) => {
        const tick = low + i * 0.05,
          y = position(tick);
        return `<path class="gridline" d="M0 ${y}h600"/><text x="-29" y="${y + 5}">${tick.toFixed(2)}</text>`;
      }).join("")}
      ${pairs
        .map(([a, b], i) => {
          const x = i * 30 + 15,
            y = position(a[key]),
            z = position(b[key]);
          return `<g><title>Seed ${a.seed}, model ${f(a[key])}, count ${f(b[key])}</title>
          <path stroke="#000" stroke-width="2" d="M${x} ${y}V${z}"/>
          <circle fill="var(--series)" cx="${x}" cy="${y}" r="6"/>
          <path fill="var(--clay)" d="M${x} ${z - 6}l6 6 -6 6 -6 -6z"/>
          ${i % 4 === 0 || i === 19 ? `<text x="${x}" y="325">${a.seed}</text>` : ""}</g>`;
        })
        .join("")}
    </svg>`;
  $("robust").innerHTML =
    `<h3>${wins} of ${pairs.length} splits favour ${names[model].toLowerCase()}</h3>
    <p>Mean ${labels[key]} reaches <strong>${result(0)}</strong> for the model and <strong>${result(1)}</strong> for target count.</p>
    <p>${
      design === "grouped"
        ? `The ${c.drugs} drugs have ${profiles} distinct profiles. Holding out 20% of profiles removes exact overlap. Related drugs can still appear on both sides.`
        : `In the original split, ${original[0].shared} of ${original[0].n_test} test drugs share a profile with a training drug.`
    }</p>`;
  $("seeds").innerHTML = table(
    ["Seed", "Test drugs", "Shared", "Model", "Count"],
    pairs.map(([a, b]) => [a.seed, a.n_test, a.shared, f(a[key]), f(b[key])]),
  );
}
["design", "fit", "metric"].forEach((id) => bind(id, repeated));
repeated();

function examples() {
  const t = $("example").value;
  $("cases").innerHTML =
    `<h3>Logistic decisions at 0.5</h3>` +
    table(
      ["Prediction", "Listed", "Unrecorded"],
      decisions[t].map((row, i) => [i === 0 ? "Positive" : "Negative", ...row]),
    ) +
    `<p class="note">The model balances class weights during training. Its scores do not measure how often a reaction occurs in patients.</p>`;
  const top = coefficients[t];
  const selected = [
    ...top.filter((v) => v[1] > 0).slice(0, 3),
    ...top.filter((v) => v[1] < 0).slice(0, 3),
  ];
  $("weights").innerHTML =
    `<h3>Largest weights for ${t.toLowerCase()}</h3>` +
    selected
      .map(
        ([
          name,
          value,
        ]) => `<div class="weight"><span>${name.replaceAll("_", " ")}</span>
      <span><i style="width:${(Math.abs(value) * 45) / Math.max(...selected.map((v) => Math.abs(v[1])))}%;${value < 0 ? "right:50%;background:var(--clay)" : "left:50%"}"></i></span>
      <strong>${sign(value)}</strong></div>`,
      )
      .join("") +
    `<p class="note">Positive weights raise the score. Negative weights lower it.</p>`;
}
bind("example", examples);
examples();
const groupedROC = (model) =>
  mean(
    splits
      .filter((r) => r.design === "grouped" && r.model === model)
      .map((r) => r.roc),
  );
$("finding").innerHTML = `<div class="big">${f(groupedROC(models[0]))}</div>
  <h3>Mean ROC-AUC across grouped splits</h3>
  <p>Logistic regression ranked recorded associations better than counting targets alone (${f(groupedROC(models[2]))}). A perfect ranking would score 1.000.</p>
  <p>For these frequent outcomes, predicting every association still gave higher F1 on the original split.</p>`;
$("export").href = URL.createObjectURL(
  new Blob([JSON.stringify(window.ADR_DATA)], { type: "application/json" }),
);

const slides = Array.from(document.querySelectorAll("section"));
let page = 0,
  all = false;
options(
  "jump",
  slides.map((s) => s.id),
  (id) => $(id).dataset.title,
);
function show() {
  page = Math.max(
    0,
    slides.findIndex((s) => "#" + s.id === location.hash),
  );
  slides.forEach((s, i) => s.classList.toggle("active", page === i));
  $("jump").value = slides[page].id;
  $("position").textContent = `${page + 1} / ${slides.length}`;
  $("prev").disabled = !page;
  $("next").textContent = page === slides.length - 1 ? "Restart" : "Next";
  $("progress").innerHTML = slides
    .map(
      (s, i) => `<a href="#${s.id}" aria-label="${s.dataset.title}"
    aria-current="${page === i ? "step" : "false"}" class="${page >= i ? "filled" : ""}"></a>`,
    )
    .join("");
  document.title = slides[page].dataset.title + " · ADRpredict";
  if (all) slides[page].scrollIntoView();
  else window.scrollTo(0, 0);
}
const go = (idx) => {
  location.hash = slides[Math.max(0, idx) % slides.length].id;
};
$("next").onclick = () => go(page + 1);
$("prev").onclick = () => go(page - 1);
$("print").onclick = () => window.print();
$("mode").onclick = () => {
  if (all) {
    const current = slides
      .filter((s) => s.getBoundingClientRect().top < innerHeight / 2)
      .pop();
    if (current) history.replaceState(null, "", "#" + current.id);
  }
  all = !all;
  document.body.classList.toggle("reading", all);
  $("mode").textContent = all ? "Slide view" : "Read all";
  show();
};
bind("jump", () => {
  location.hash = $("jump").value;
});
window.addEventListener("hashchange", show);
window.addEventListener("keydown", (event) => {
  if (
    event.target.matches("select,input") ||
    event.ctrlKey ||
    event.altKey ||
    event.metaKey ||
    all
  )
    return;
  const target = {
    ArrowLeft: page - 1,
    ArrowRight: page + 1,
    Home: 0,
    End: slides.length - 1,
  }[event.key];
  if (target != null) {
    event.preventDefault();
    go(target);
  }
});
let beforePrint = -1;
window.addEventListener("beforeprint", () => {
  beforePrint = Number(
    $("quiz").querySelector('[aria-pressed="true"]')?.dataset.i ?? -1,
  );
  if (beforePrint < 0) quiz(1);
});
window.addEventListener("afterprint", () => quiz(beforePrint));
show();
