"use strict";

const $ = id => document.getElementById(id);
const kinds = {
  dong: ["행정동", "#4c917b", 8],
  sgg: ["시군구", "#396282", 13],
  sido: ["시도", "#284c48", 17],
  area: ["상권", "#c77b33", 11],
  station: ["역", "#8264a3", 8]
};
const relations = {
  locatedIn: "소속 행정구역",
  stationIn: "역 소재지",
  areaDong: "상권·동",
  nearStation: "500m 역세권"
};
const sourceNames = {
  "admdong-2026": "6부속 행정동 경계",
  "rone-mid": "R-ONE 중대형",
  "rone-coll": "R-ONE 집합"
};
const unit = key => /임대료$/.test(key) ? "천원/㎡" : /공실률$|전환율$/.test(key) ? "%" : ["매출액", "카드매출"].includes(key) ? "원" : ["주민수", "종사자수"].includes(key) ? "명" : "";
const kind = id => id.split("/")[0];
const fmt = x => String(x).replace(/\B(?=(\d{3})+(?!\d)(?:\.|$))/g, ",");

function number(x) {
  const [whole, decimal] = String(x).split(".");
  return fmt(whole) + (decimal ? "." + decimal : "");
}

function el(tag, text, cls) {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  if (cls) element.className = cls;
  return element;
}

function chip(id) {
  const dot = el("span", undefined, "chip");
  dot.style.background = kinds[kind(id)][1];
  return dot;
}

async function start() {
  const response = await fetch("graph.json");
  if (!response.ok) throw Error("graph.json을 불러올 수 없습니다.");
  // Keep decimal property values from the JSON token for the detail panel.
  const graph = JSON.parse(await response.text(), (key, val, context) =>
    typeof val === "number" && !["lat", "lng"].includes(key) && context?.source?.includes(".") ? context.source : val);
  if (!window.vis || !window.L) throw Error("그래프·지도 라이브러리를 불러올 수 없습니다. 네트워크 연결을 확인하세요.");
  const byId = new Map(graph.nodes.map(n => [n.id, n]));
  const adjacent = new Map(graph.nodes.map(n => [n.id, []]));
  const parent = new Map();
  for (const edge of graph.edges) {
    adjacent.get(edge.source).push([edge.target, edge]);
    adjacent.get(edge.target).push([edge.source, edge]);
    if (edge.label === "locatedIn" || edge.label === "stationIn") parent.set(edge.source, edge.target);
  }
  const regions = graph.nodes.filter(n => kind(n.id) === "sido");
  const nameOrder = (a, b) => a.label.localeCompare(b.label, "ko") || a.id.localeCompare(b.id);

  function options(select, nodes, all) {
    select.replaceChildren();
    if (all) select.add(new Option(all, ""));
    for (const n of nodes.sort(nameOrder)) select.add(new Option(n.label, n.id));
  }
  const enabled = new Set(Object.keys(kinds));
  for (const [id, [name]] of Object.entries(kinds)) {
    const label = el("label");
    const input = el("input");
    input.type = "checkbox";
    input.checked = true;
    input.value = id;
    input.onchange = () => {
      input.checked ? enabled.add(id) : enabled.delete(id);
      draw();
    };
    label.append(chip(id), document.createTextNode(name), input);
    $("types").append(label);
  }
  for (const [label, val] of [
      ["전체 노드", graph.meta.nodeCount],
      ["전체 연결", graph.meta.edgeCount],
      ["KG 트리플", graph.meta.kgTriples]
    ]) {
    const item = el("span", label);
    item.append(el("strong", number(val)));
    $("meta").append(item);
  }

  for (const [name, period] of Object.entries(graph.meta.periods)) {
    const row = el("div", undefined, "property");
    row.append(el("span", name), el("strong", period));
    $("periods").append(row);
  }

  let mode = "local",
    savedRegion = "sido/11",
    savedDistrict = "sgg/11440";
  let visible = new Set(),
    active = null,
    activeMarker = null,
    highlighted = [],
    nodeData;
  let plotted = [],
    frame = 0;
  const canvasText = document.createElement("canvas").getContext("2d");

  function scheduleLabels() {
    cancelAnimationFrame(frame);
    frame = requestAnimationFrame(placeLabels);
  }

  function placeLabels() {
    if (!nodeData || !plotted.length) return;
    const scale = network.getScale(),
      size = Math.min(20, 15 * scale);
    const occupied = [],
      updates = [],
      hits = new Set(highlighted);
    const priority = {
      sido: 0,
      sgg: 1,
      dong: 2,
      area: 3,
      station: 4
    };
    const ordered = [...plotted].sort((a, b) => Number(b.id === active) - Number(a.id === active) ||
      Number(hits.has(b.id)) - Number(hits.has(a.id)) || priority[kind(a.id)] - priority[kind(b.id)]);
    canvasText.font = size + "px Malgun Gothic, sans-serif";
    const viewport = $("network").getBoundingClientRect();
    for (const point of ordered) {
      const k = kind(point.id),
        n = byId.get(point.id);
      const pos = network.canvasToDOM(point),
        w = canvasText.measureText(n.label).width + 10;
      const y = pos.y + point.size * scale;
      const rect = [pos.x - w / 2, y, pos.x + w / 2, y + size + 7];
      let label = "";
      const show = point.id === active || hits.has(point.id) || (mode === "nation" && scale < 0.7 ? k === "sido" : size >= 8);
      if (show && rect[0] >= 0 && rect[1] >= 0 && rect[2] <= viewport.width && rect[3] <= viewport.height &&
        !occupied.some(b => rect[0] < b[2] && rect[2] > b[0] && rect[1] < b[3] && rect[3] > b[1])) {
        label = n.label;
        occupied.push(rect);
      }
      if (nodeData.get(point.id).label !== label) updates.push({
        id: point.id,
        label
      });
    }
    if (updates.length) nodeData.update(updates);
  }
  const markers = new Map();
  const network = new vis.Network($("network"), {}, {
    physics: false,
    layout: {
      improvedLayout: false
    },
    nodes: {
      shape: "dot",
      borderWidth: 1.5,
      font: {
        face: "Malgun Gothic, sans-serif",
        size: 15,
        color: "#233e35",
        strokeWidth: 3,
        strokeColor: "#f5f8f3"
      }
    },
    edges: {
      smooth: false,
      color: {
        color: "#acbfb3",
        highlight: "#15644e",
        opacity: 0.7
      },
      width: 1
    },
    interaction: {
      hover: false,
      dragNodes: false,
      hideEdgesOnDrag: true,
      selectConnectedEdges: false
    }
  });
  const map = L.map("map", {
    preferCanvas: true,
    scrollWheelZoom: false
  }).setView([36.3, 127.6], 7);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
  }).addTo(map);
  const layer = L.layerGroup().addTo(map);
  const observer = new ResizeObserver(() => {
    map.invalidateSize();
    network.redraw();
    scheduleLabels();
  });
  observer.observe($("map"));

  function districts(selected) {
    options($("district"), graph.nodes.filter(n => kind(n.id) === "sgg" && parent.get(n.id) === $("province").value), "시군구 전체");
    $("district").disabled = !$("province").value;
    $("district").value = selected || "";
  }

  function switchMode(next) {
    if (mode === "local" && next === "nation") {
      savedRegion = $("province").value;
      savedDistrict = $("district").value;
    }
    mode = next;
    $("local").setAttribute("aria-pressed", mode === "local");
    $("nation").setAttribute("aria-pressed", mode === "nation");
    options($("province"), [...regions], mode === "nation" ? "전국 전체" : null);
    $("province").value = mode === "local" ? savedRegion : "";
    districts(mode === "local" ? savedDistrict : "");
    $("search").value = "";
    draw();
  }

  function inScope() {
    const gu = $("district").value,
      region = $("province").value;
    if (!region) return new Set(byId.keys());
    const ids = new Set([region]);
    for (const n of graph.nodes) {
      const k = kind(n.id),
        p = parent.get(n.id);
      if (k === "sgg" && (gu ? n.id === gu : p === region)) ids.add(n.id);
      if (k === "dong" && (gu ? p === gu : parent.get(p) === region)) ids.add(n.id);
    }
    for (const e of graph.edges) {
      if ((e.label === "areaDong" || e.label === "stationIn") && ids.has(e.target)) ids.add(e.source);
      if (e.label === "nearStation" && ids.has(e.source)) ids.add(e.target);
    }
    return ids;
  }

  function markerStyle(id) {
    return {
      radius: kind(id) === "sido" ? 5 : 3.5,
      weight: 1,
      color: "#fff",
      fillColor: kinds[kind(id)][1],
      fillOpacity: 0.85
    };
  }

  function setSelection(id, focus = false) {
    if (!visible.has(id)) return;
    if (activeMarker) activeMarker.setStyle(markerStyle(active));
    active = id;
    const n = byId.get(id);
    network.selectNodes([id], false);
    if (focus) network.focus(id, {
      scale: Math.max(network.getScale(), 0.85),
      animation: false
    });
    activeMarker = markers.get(id);
    activeMarker.setStyle({
      radius: 7,
      color: "#142f27",
      weight: 2,
      fillOpacity: 1
    }).bringToFront();
    map.panTo([n.lat, n.lng], {
      animate: false
    });
    detail(n);
    scheduleLabels();
  }

  function detail(n) {
    const box = $("detail");
    box.replaceChildren();
    box.append(el("span", kinds[kind(n.id)][0], "badge"), el("h3", n.label), el("code", n.id));
    for (const [k, v] of Object.entries(n.props)) {
      const row = el("div", undefined, "property");
      if (Array.isArray(v)) {
        row.append(el("span", "상위 업종"), el("strong", v.map(item => item.업종 + " " + number(item.수)).join(" · ")));
      } else {
        const text = typeof v === "number" || (typeof v === "string" && /^-?\d+\.\d+$/.test(v)) ? number(v) : v;
        row.append(el("span", k.replaceAll("_", " ")), el("strong", text + (unit(k) ? " " + unit(k) : "")));
      }
      box.append(row);
    }
    box.append(el("div", "출처", "section-title"), el("p", n.sources.map(s => sourceNames[s] || s + "번").join(" · "), "src"));
    const neighbors = [...adjacent.get(n.id)].sort(([a], [b]) => nameOrder(byId.get(a), byId.get(b)));
    box.append(el("div", "연결 " + number(neighbors.length) + "건", "section-title"));
    const links = el("div");
    links.id = "links";
    for (const [id, e] of neighbors) {
      const btn = el("button");
      btn.type = "button";
      const relationship = relations[e.label] + (e.weight !== undefined ? " · " + number(e.weight) + "개 점포" : "");
      btn.append(chip(id), document.createTextNode(byId.get(id).label), el("small", relationship));
      btn.onclick = () => {
        if (!visible.has(id)) {
          enabled.add(kind(id));
          document.querySelector('#types input[value="' + kind(id) + '"]').checked = true;
          if (!inScope().has(id)) switchMode("nation");
          else draw();
        }
        setSelection(id, true);
      };
      links.append(btn);
    }
    box.append(links);
  }

  function search(move = true) {
    const term = $("search").value.trim().toLocaleLowerCase("ko");
    const hits = term ? [...visible].filter(id => byId.get(id).label.toLocaleLowerCase("ko").includes(term)) : [];
    const previous = highlighted;
    highlighted = hits;
    const changes = new Map();
    for (const id of previous)
      if (visible.has(id)) changes.set(id, {
        id,
        borderWidth: 1.5,
        color: {
          border: "#f7faf6"
        }
      });
    for (const id of hits) changes.set(id, {
      id,
      borderWidth: 5,
      color: {
        border: "#c65119"
      }
    });
    if (changes.size) nodeData.update([...changes.values()]);
    scheduleLabels();
    $("matches").replaceChildren();
    if (term && !hits.length) $("matches").textContent = "현재 범위에 일치하는 이름이 없습니다.";
    if (hits.length) {
      $("matches").append(el("small", "일치 " + number(hits.length) + "개"));
      for (const id of hits.slice(0, 10)) {
        const b = el("button");
        b.append(chip(id), document.createTextNode(byId.get(id).label), el("small", kinds[kind(id)][0]));
        b.onclick = () => setSelection(id, true);
        $("matches").append(b);
      }
      if (move) setSelection(hits[0], true);
    }
  }

  function fitGraph() {
    if (!plotted.length) return;
    const xs = plotted.map(n => n.x),
      ys = plotted.map(n => n.y);
    const left = Math.min(...xs),
      right = Math.max(...xs),
      top = Math.min(...ys),
      bottom = Math.max(...ys);
    const box = $("network").getBoundingClientRect();
    const scale = Math.min(1.8, (box.width - 70) / Math.max(80, right - left), (box.height - 70) / Math.max(80, bottom - top));
    network.moveTo({
      position: {
        x: (left + right) / 2,
        y: (top + bottom) / 2
      },
      scale: Math.max(0.01, scale),
      animation: false
    });
    scheduleLabels();
  }

  function draw() {
    const previous = active,
      gu = $("district").value,
      region = $("province").value;
    const title = [region, gu].filter(Boolean).map(id => byId.get(id).label).join(" ");
    $("scope").textContent = title || "전국 전체";
    visible = new Set([...inScope()].filter(id => enabled.has(kind(id))));
    const nodes = [...visible].map(id => byId.get(id));
    const edges = graph.edges.filter(e => visible.has(e.source) && visible.has(e.target));
    const national = mode === "nation";
    const coordScale = national ? 280 : 8000;
    const origin = byId.get(gu || region) || {
      lng: 127.4,
      lat: 36.25
    };
    const items = nodes.map(n => {
      const k = kind(n.id),
        color = kinds[k][1];
      return {
        id: n.id,
        label: "",
        title: el("span", n.label),
        shape: "dot",
        size: kinds[k][2],
        fixed: true,
        x: (n.lng - origin.lng) * coordScale * 0.8,
        y: (origin.lat - n.lat) * coordScale,
        color: {
          background: color,
          border: "#f7faf6",
          highlight: {
            background: color,
            border: "#163c32"
          }
        }
      };
    });
    // Separate nearby regional symbols while preserving their geographic arrangement.
    if (!national && items.length <= 300) {
      for (let pass = 0; pass < 12; pass++)
        for (let i = 0; i < items.length; i++)
          for (let j = i + 1; j < items.length; j++) {
            const a = items[i],
              b = items[j],
              dx = b.x - a.x || 0.01,
              dy = b.y - a.y || 0.01,
              d = Math.hypot(dx, dy);
            if (d < 46) {
              const push = (46 - d) / (2 * d);
              a.x -= dx * push;
              a.y -= dy * push;
              b.x += dx * push;
              b.y += dy * push;
            }
          }
    }
    nodeData = new vis.DataSet(items);
    network.setData({
      nodes: nodeData,
      edges: edges.map(e => ({
        from: e.source,
        to: e.target,
        color: {
          color: e.label === "areaDong" ? "#c5a37a" : e.label === "nearStation" ? "#b7a9c6" : "#8cae9b"
        },
        width: e.label === "locatedIn" ? 1.4 : 0.8
      }))
    });
    plotted = items;
    fitGraph();
    layer.clearLayers();
    markers.clear();
    activeMarker = null;
    active = null;
    highlighted = [];
    for (const n of nodes) {
      const marker = L.circleMarker([n.lat, n.lng], markerStyle(n.id)).addTo(layer);
      marker.bindTooltip(el("span", n.label));
      marker.on("click", () => setSelection(n.id, true));
      markers.set(n.id, marker);
    }
    if (nodes.length) map.fitBounds(nodes.map(n => [n.lat, n.lng]), {
      padding: [10, 10],
      maxZoom: 14,
      animate: false
    });
    $("counts").textContent = "노드 " + number(nodes.length) + " · 연결 " + number(edges.length);
    $("map-count").textContent = number(nodes.length) + "개 위치";
    $("status").textContent = nodes.length ? "" : "선택한 조건에 맞는 노드가 없습니다.";
    $("detail").textContent = "그래프나 지도에서 노드를 선택하세요.";
    const initial = visible.has(previous) ? previous : visible.has(gu) ? gu : visible.has(region) ? region : null;
    if (initial) {
      // Keep the map fitted to the region on filter changes.
      detail(byId.get(initial));
      active = initial;
      network.selectNodes([initial], false);
      activeMarker = markers.get(initial);
      activeMarker.setStyle({
        radius: 6,
        color: "#142f27",
        weight: 2
      }).bringToFront();
    }
    search(false);
  }
  network.on("zoom", scheduleLabels);
  network.on("dragEnd", scheduleLabels);
  network.on("click", e => {
    if (e.nodes.length) setSelection(e.nodes[0]);
  });
  $("local").onclick = () => {
    if (mode !== "local") switchMode("local");
  };
  $("nation").onclick = () => switchMode("nation");
  $("province").onchange = () => {
    districts("");
    draw();
  };
  $("district").onchange = draw;
  $("search").oninput = () => search();
  $("zoom-in").onclick = () => {
    network.moveTo({
      scale: network.getScale() * 1.35
    });
    scheduleLabels();
  };
  $("zoom-out").onclick = () => {
    network.moveTo({
      scale: network.getScale() / 1.35
    });
    scheduleLabels();
  };
  $("fit").onclick = fitGraph;
  switchMode("local");
}
start().catch(error => {
  $("scope").textContent = "그래프를 열 수 없습니다";
  $("status").textContent = error.message;
  console.error(error);
});
