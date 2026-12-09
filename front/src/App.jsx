import { useEffect, useMemo, useRef, useState } from "react";
import "./App.css";

const API_BASE = "http://127.0.0.1:8000";

const NODE_STYLES = {
  персонаж: { color: "#ff6b6b", radius: 16, label: "Персонаж" },
  произведение: { color: "#4ecdc4", radius: 18, label: "Произведение" },
  фракция: { color: "#ffd166", radius: 15, label: "Фракция" },
  локация: { color: "#95e1d3", radius: 14, label: "Локация" },
  способность: { color: "#c7b3e5", radius: 13, label: "Способность" },
  оружие: { color: "#ffb347", radius: 13, label: "Оружие" },
};

function getNodeStyle(type) {
  return (
    NODE_STYLES[type] || {
      color: "#9aa5c4",
      radius: 13,
      label: type || "Узел",
    }
  );
}

function GraphCanvas({ nodes, edges, showEdgeLabels, onOpenCharacterFromGraph }) {
  const canvasRef = useRef(null);
  const simNodesRef = useRef([]);
  const simEdgesRef = useRef([]);
  const dragRef = useRef({
    nodeId: null,
    panning: false,
    lastX: 0,
    lastY: 0,
    moved: false,
  });

  const [zoom, setZoom] = useState(1);
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const [selectedNodeId, setSelectedNodeId] = useState(null);
  const [hoveredNodeId, setHoveredNodeId] = useState(null);
  const [nodeFilter, setNodeFilter] = useState("");

  const panRef = useRef(pan);
  const zoomRef = useRef(zoom);
  const selectedRef = useRef(selectedNodeId);
  const hoveredRef = useRef(hoveredNodeId);
  const showLabelsRef = useRef(showEdgeLabels);

  panRef.current = pan;
  zoomRef.current = zoom;
  selectedRef.current = selectedNodeId;
  hoveredRef.current = hoveredNodeId;
  showLabelsRef.current = showEdgeLabels;

  useEffect(() => {
    setSelectedNodeId(null);
    setHoveredNodeId(null);
    setPan({ x: 0, y: 0 });
    setZoom(1);

    const width = 1280;
    const height = 780;
    const cx = width / 2;
    const cy = height / 2;

    const preparedNodes = nodes.map((n, index) => {
      const style = getNodeStyle(n.type);
      const goldenAngle = index * 2.3999632;
      const spread = 55 + Math.sqrt(index + 1) * 44;
      return {
        ...n,
        x: cx + Math.cos(goldenAngle) * spread,
        y: cy + Math.sin(goldenAngle) * spread,
        vx: 0,
        vy: 0,
        radius: style.radius,
        color: style.color,
      };
    });

    const nodeMap = new Map(preparedNodes.map((n) => [n.id, n]));
    const preparedEdges = edges
      .filter((e) => nodeMap.has(e.source) && nodeMap.has(e.target))
      .map((e) => ({
        source: e.source,
        target: e.target,
        relation: e.relation || "",
      }));

    simNodesRef.current = preparedNodes;
    simEdgesRef.current = preparedEdges;

    if (preparedNodes.length === 0) return;

    let animId;
    let step = 0;
    const maxSteps = 320;

    const tick = () => {
      step += 1;
      const sNodes = simNodesRef.current;
      const sEdges = simEdgesRef.current;
      const cooling = Math.max(0.05, 1 - step / maxSteps);

      const repulsion = sNodes.length > 140 ? 4200 : 7500;
      for (let i = 0; i < sNodes.length; i += 1) {
        const a = sNodes[i];
        for (let j = i + 1; j < sNodes.length; j += 1) {
          const b = sNodes[j];
          const dx = a.x - b.x;
          const dy = a.y - b.y;
          const distSq = dx * dx + dy * dy + 1;
          const dist = Math.sqrt(distSq);
          const force = (repulsion / distSq) * cooling;
          const fx = (dx / dist) * force;
          const fy = (dy / dist) * force;
          a.vx += fx;
          a.vy += fy;
          b.vx -= fx;
          b.vy -= fy;
        }
      }


      const idealLen = 175;
      for (let i = 0; i < sEdges.length; i += 1) {
        const edge = sEdges[i];
        const a = nodeMap.get(edge.source);
        const b = nodeMap.get(edge.target);
        if (!a || !b || a.id === b.id) continue;
        const dx = b.x - a.x;
        const dy = b.y - a.y;
        const dist = Math.hypot(dx, dy) || 1;
        const diff = (dist - idealLen) * 0.022 * cooling;
        const fx = (dx / dist) * diff;
        const fy = (dy / dist) * diff;
        a.vx += fx;
        a.vy += fy;
        b.vx -= fx;
        b.vy -= fy;
      }


      for (let i = 0; i < sNodes.length; i += 1) {
        const n = sNodes[i];
        if (dragRef.current.nodeId === n.id) continue;
        n.vx += (cx - n.x) * 0.005 * cooling;
        n.vy += (cy - n.y) * 0.005 * cooling;
        n.vx *= 0.8;
        n.vy *= 0.8;
        n.x += n.vx;
        n.y += n.vy;
      }

      if (step < maxSteps || dragRef.current.nodeId) {
        animId = requestAnimationFrame(tick);
      }
    };

    animId = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(animId);
  }, [nodes, edges]);


  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    let frameId;

    const render = () => {
      const dpr = window.devicePixelRatio || 1;
      const rect = canvas.getBoundingClientRect();
      const targetW = Math.max(400, Math.floor(rect.width * dpr));
      const targetH = Math.max(400, Math.floor(rect.height * dpr));

      if (canvas.width !== targetW || canvas.height !== targetH) {
        canvas.width = targetW;
        canvas.height = targetH;
      }

      ctx.save();
      ctx.scale(dpr, dpr);
      const viewW = rect.width;
      const viewH = rect.height;

      ctx.clearRect(0, 0, viewW, viewH);
      ctx.fillStyle = "#11141d";
      ctx.fillRect(0, 0, viewW, viewH);

      const currentPan = panRef.current;
      const currentZoom = zoomRef.current;
      const activeId = selectedRef.current || hoveredRef.current;

      ctx.translate(currentPan.x, currentPan.y);
      ctx.scale(currentZoom, currentZoom);


      ctx.strokeStyle = "rgba(255, 255, 255, 0.03)";
      ctx.lineWidth = 1;
      const gridStep = 80;
      for (let gx = -1200; gx <= 2600; gx += gridStep) {
        ctx.beginPath();
        ctx.moveTo(gx, -1200);
        ctx.lineTo(gx, 2200);
        ctx.stroke();
      }
      for (let gy = -1200; gy <= 2200; gy += gridStep) {
        ctx.beginPath();
        ctx.moveTo(-1200, gy);
        ctx.lineTo(2600, gy);
        ctx.stroke();
      }

      const sNodes = simNodesRef.current;
      const sEdges = simEdgesRef.current;
      const nodeMap = new Map(sNodes.map((n) => [n.id, n]));

      const connectedIds = new Set();
      if (activeId) {
        connectedIds.add(activeId);
        for (const e of sEdges) {
          if (e.source === activeId) connectedIds.add(e.target);
          if (e.target === activeId) connectedIds.add(e.source);
        }
      }

      for (const e of sEdges) {
        const a = nodeMap.get(e.source);
        const b = nodeMap.get(e.target);
        if (!a || !b) continue;

        const isHighlighted =
          activeId && (e.source === activeId || e.target === activeId);
        const dimmed = activeId && !isHighlighted;

        ctx.strokeStyle = isHighlighted
          ? "#82aaff"
          : dimmed
          ? "rgba(130, 145, 180, 0.12)"
          : "rgba(155, 172, 210, 0.36)";
        ctx.lineWidth = isHighlighted ? 2.6 : 1.4;

        ctx.beginPath();
        ctx.moveTo(a.x, a.y);
        ctx.lineTo(b.x, b.y);
        ctx.stroke();

        const dx = b.x - a.x;
        const dy = b.y - a.y;
        const dist = Math.hypot(dx, dy) || 1;
        const ux = dx / dist;
        const uy = dy / dist;
        const tipX = b.x - ux * (b.radius + 4);
        const tipY = b.y - uy * (b.radius + 4);
        const arrowSize = isHighlighted ? 8.5 : 6.5;

        ctx.fillStyle = ctx.strokeStyle;
        ctx.beginPath();
        ctx.moveTo(tipX, tipY);
        ctx.lineTo(
          tipX - arrowSize * (ux * 0.85 + uy * 0.5),
          tipY - arrowSize * (uy * 0.85 - ux * 0.5)
        );
        ctx.lineTo(
          tipX - arrowSize * (ux * 0.85 - uy * 0.5),
          tipY - arrowSize * (uy * 0.85 + ux * 0.5)
        );
        ctx.closePath();
        ctx.fill();

        if (
          e.relation &&
          (showLabelsRef.current || isHighlighted) &&
          !dimmed
        ) {
          const midX = (a.x + b.x) / 2;
          const midY = (a.y + b.y) / 2;
          ctx.font = "600 12px system-ui, sans-serif";
          const textW = ctx.measureText(e.relation).width;
          ctx.fillStyle = "rgba(17, 20, 29, 0.88)";
          ctx.fillRect(midX - textW / 2 - 4, midY - 14, textW + 8, 17);
          ctx.fillStyle = isHighlighted ? "#dce8ff" : "#b4bdd4";
          ctx.textAlign = "center";
          ctx.fillText(e.relation, midX, midY - 2);
        }
      }


      for (const n of sNodes) {
        const isSelected = n.id === selectedRef.current;
        const isHovered = n.id === hoveredRef.current;
        const isConnected = connectedIds.has(n.id);
        const dimmed = activeId && !isConnected;

        ctx.globalAlpha = dimmed ? 0.22 : 1;

        if (isSelected || isHovered) {
          ctx.beginPath();
          ctx.arc(n.x, n.y, n.radius + 7, 0, Math.PI * 2);
          ctx.fillStyle = "rgba(130, 170, 255, 0.3)";
          ctx.fill();
        }

        ctx.beginPath();
        ctx.arc(n.x, n.y, n.radius, 0, Math.PI * 2);
        ctx.fillStyle = n.color;
        ctx.fill();
        ctx.lineWidth = isSelected ? 3 : 1.8;
        ctx.strokeStyle = isSelected ? "#ffffff" : "#0d1017";
        ctx.stroke();

        const labelFont =
          isSelected || isHovered
            ? "700 14px system-ui, sans-serif"
            : "600 13px system-ui, sans-serif";
        ctx.font = labelFont;
        ctx.textAlign = "center";
        const labelY = n.y + n.radius + 17;
        const metrics = ctx.measureText(n.name);
        const boxW = metrics.width + 10;
        const boxH = 19;

        ctx.fillStyle = "rgba(17, 20, 29, 0.85)";
        ctx.fillRect(n.x - boxW / 2, labelY - 13, boxW, boxH);

        ctx.fillStyle = dimmed ? "#8b93ab" : "#f3f6fc";
        ctx.fillText(n.name, n.x, labelY);
      }

      ctx.globalAlpha = 1;
      ctx.restore();
      frameId = requestAnimationFrame(render);
    };

    frameId = requestAnimationFrame(render);
    return () => cancelAnimationFrame(frameId);
  }, [nodes, edges]);

  const screenToGraph = (clientX, clientY) => {
    const rect = canvasRef.current.getBoundingClientRect();
    const sx = clientX - rect.left;
    const sy = clientY - rect.top;
    return {
      x: (sx - panRef.current.x) / zoomRef.current,
      y: (sy - panRef.current.y) / zoomRef.current,
    };
  };

  const findNodeAt = (gx, gy) => {
    const sNodes = simNodesRef.current;
    for (let i = sNodes.length - 1; i >= 0; i -= 1) {
      const n = sNodes[i];
      const dist = Math.hypot(gx - n.x, gy - n.y);
      if (dist <= n.radius + 7) return n;
    }
    return null;
  };

  const focusOnNode = (nodeId) => {
    const target = simNodesRef.current.find((n) => n.id === nodeId);
    const canvas = canvasRef.current;
    setSelectedNodeId(nodeId);
    if (target && canvas) {
      const rect = canvas.getBoundingClientRect();
      const currentZoom = zoomRef.current;
      setPan({
        x: rect.width / 2 - target.x * currentZoom,
        y: rect.height / 2 - target.y * currentZoom,
      });
    }
  };

  const handleMouseDown = (e) => {
    const { x, y } = screenToGraph(e.clientX, e.clientY);
    const hit = findNodeAt(x, y);
    dragRef.current = {
      nodeId: hit ? hit.id : null,
      panning: !hit,
      lastX: e.clientX,
      lastY: e.clientY,
      moved: false,
    };
    if (hit) {
      setSelectedNodeId(hit.id);
    }
  };

  const handleMouseMove = (e) => {
    const dxScreen = e.clientX - dragRef.current.lastX;
    const dyScreen = e.clientY - dragRef.current.lastY;
    if (Math.abs(dxScreen) > 2 || Math.abs(dyScreen) > 2) {
      dragRef.current.moved = true;
    }

    if (dragRef.current.nodeId) {
      const { x, y } = screenToGraph(e.clientX, e.clientY);
      const target = simNodesRef.current.find(
        (n) => n.id === dragRef.current.nodeId
      );
      if (target) {
        target.x = x;
        target.y = y;
        target.vx = 0;
        target.vy = 0;
      }
      dragRef.current.lastX = e.clientX;
      dragRef.current.lastY = e.clientY;
      return;
    }

    if (dragRef.current.panning) {
      setPan((prev) => ({
        x: prev.x + dxScreen,
        y: prev.y + dyScreen,
      }));
      dragRef.current.lastX = e.clientX;
      dragRef.current.lastY = e.clientY;
      return;
    }

    const { x, y } = screenToGraph(e.clientX, e.clientY);
    const hit = findNodeAt(x, y);
    setHoveredNodeId(hit ? hit.id : null);
  };

  const handleMouseUp = () => {
    if (dragRef.current.panning && !dragRef.current.moved) {
      setSelectedNodeId(null);
    }
    dragRef.current.nodeId = null;
    dragRef.current.panning = false;
  };

  const handleWheel = (e) => {
    e.preventDefault();
    const factor = e.deltaY < 0 ? 1.14 : 0.88;
    setZoom((prev) =>
      Math.min(2.6, Math.max(0.35, Number((prev * factor).toFixed(2))))
    );
  };

  const selectedNode = useMemo(
    () => nodes.find((n) => n.id === selectedNodeId) || null,
    [nodes, selectedNodeId]
  );

  const selectedNodeEdges = useMemo(() => {
    if (!selectedNodeId) return [];
    const byId = new Map(nodes.map((n) => [n.id, n]));
    return edges
      .filter((e) => e.source === selectedNodeId || e.target === selectedNodeId)
      .map((e) => {
        const outgoing = e.source === selectedNodeId;
        const otherId = outgoing ? e.target : e.source;
        const other = byId.get(otherId);
        return {
          outgoing,
          relation: e.relation,
          otherName: other ? other.name : otherId,
          otherType: other ? other.type : "",
        };
      });
  }, [nodes, edges, selectedNodeId]);

  const presentTypes = useMemo(() => {
    const unique = Array.from(new Set(nodes.map((n) => n.type).filter(Boolean)));
    return unique.length > 0 ? unique : Object.keys(NODE_STYLES);
  }, [nodes]);

  const filteredQuickNodes = useMemo(() => {
    const q = nodeFilter.trim().toLowerCase();
    if (!q) return nodes.slice(0, 20);
    return nodes
      .filter((n) => n.name.toLowerCase().includes(q))
      .slice(0, 20);
  }, [nodes, nodeFilter]);

  return (
    <div className="graph-stage-wrap">
      <div className="graph-toolbar-row">
        <div className="legend">
          {presentTypes.map((type) => {
            const st = getNodeStyle(type);
            return (
              <span className="legend-item" key={type}>
                <span
                  className="legend-dot"
                  style={{ backgroundColor: st.color }}
                />
                {type}
              </span>
            );
          })}
        </div>

        <div className="zoom-controls">
          <button
            type="button"
            className="btn-secondary"
            onClick={() =>
              setZoom((z) => Math.max(0.35, Number((z - 0.15).toFixed(2))))
            }
          >
            −
          </button>
          <span className="zoom-label">{Math.round(zoom * 100)}%</span>
          <button
            type="button"
            className="btn-secondary"
            onClick={() =>
              setZoom((z) => Math.min(2.6, Number((z + 0.15).toFixed(2))))
            }
          >
            +
          </button>
          <button
            type="button"
            className="btn-secondary"
            onClick={() => {
              setZoom(1);
              setPan({ x: 0, y: 0 });
              setSelectedNodeId(null);
            }}
          >
            Сброс вида
          </button>
        </div>
      </div>

      <div className="graph-workspace">
        <div className="canvas-box">
          {nodes.length === 0 ? (
            <div className="empty-graph">
              Нет узлов для отображения. Измените режим, лимит или введите имя
              персонажа для режима «Окружение персонажа».
            </div>
          ) : (
            <canvas
              ref={canvasRef}
              className="graph-canvas"
              onMouseDown={handleMouseDown}
              onMouseMove={handleMouseMove}
              onMouseUp={handleMouseUp}
              onMouseLeave={handleMouseUp}
              onWheel={handleWheel}
            />
          )}
        </div>

        <aside className="graph-sidepanel">
          <div className="card">
            <h3>Быстрый переход к узлу</h3>
            <input
              type="text"
              className="side-search"
              value={nodeFilter}
              onChange={(e) => setNodeFilter(e.target.value)}
              placeholder="Найти узел на графе..."
            />
            <div className="quick-chips">
              {filteredQuickNodes.map((n) => (
                <button
                  key={n.id}
                  type="button"
                  className={
                    selectedNodeId === n.id ? "chip-btn active" : "chip-btn"
                  }
                  onClick={() => focusOnNode(n.id)}
                >
                  {n.name}
                </button>
              ))}
            </div>
          </div>

          <div className="card graph-inspector">
            <h3>Инспектор узла</h3>
            {selectedNode ? (
              <div>
                <div className="inspector-title">{selectedNode.name}</div>
                <div className="inspector-meta">
                  Тип: <span className="badge">{selectedNode.type}</span>
                </div>

                {selectedNode.type === "персонаж" && (
                  <button
                    type="button"
                    className="btn-primary inspector-btn"
                    onClick={() => onOpenCharacterFromGraph(selectedNode.name)}
                  >
                    Открыть карточку персонажа
                  </button>
                )}

                <div className="inspector-edges">
                  <h4>Связи ({selectedNodeEdges.length})</h4>
                  {selectedNodeEdges.length === 0 ? (
                    <p className="muted">Прямых связей на текущем графе нет.</p>
                  ) : (
                    <ul className="simple-list">
                      {selectedNodeEdges.map((item, idx) => (
                        <li key={`${item.otherName}-${idx}`}>
                          {item.outgoing ? (
                            <>
                              <strong>{item.relation || "связан с"}</strong> →{" "}
                              {item.otherName}
                            </>
                          ) : (
                            <>
                              {item.otherName} →{" "}
                              <strong>{item.relation || "связан с"}</strong>
                            </>
                          )}
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              </div>
            ) : (
              <p className="muted">
                Нажмите на любой узел на схеме или выберите его в списке выше,
                чтобы подсветить связи. Узлы можно перетаскивать, а поле — двигать
                и масштабировать колёсиком.
              </p>
            )}
          </div>
        </aside>
      </div>
    </div>
  );
}

export default function App() {
  const [activeTab, setActiveTab] = useState("characters");
  const [health, setHealth] = useState(null);
  const [healthError, setHealthError] = useState("");

  const [searchQuery, setSearchQuery] = useState("");
  const [characters, setCharacters] = useState([]);
  const [exactMatch, setExactMatch] = useState(null);
  const [selectedCharacter, setSelectedCharacter] = useState(null);
  const [relations, setRelations] = useState([]);
  const [charLoading, setCharLoading] = useState(false);
  const [charError, setCharError] = useState("");

  const [graphMode, setGraphMode] = useState("characters");
  const [maxNodes, setMaxNodes] = useState(100);
  const [neighborhoodChar, setNeighborhoodChar] = useState("");
  const [showEdgeLabels, setShowEdgeLabels] = useState(false);
  const [graphData, setGraphData] = useState({
    nodes: [],
    edges: [],
    total_nodes: 0,
    total_edges: 0,
  });
  const [graphLoading, setGraphLoading] = useState(false);
  const [graphError, setGraphError] = useState("");

  const [question, setQuestion] = useState("");
  const [includeContext, setIncludeContext] = useState(false);
  const [answer, setAnswer] = useState("");
  const [ragContext, setRagContext] = useState("");
  const [ragLoading, setRagLoading] = useState(false);
  const [ragError, setRagError] = useState("");

  const loadHealth = async () => {
    try {
      setHealthError("");
      const res = await fetch(`${API_BASE}/health`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      setHealth(data);
    } catch (err) {
      setHealth(null);
      setHealthError(err.message || "Нет связи с бэкендом");
    }
  };

  const loadCharacters = async (query = "", preferredName = "") => {
    try {
      setCharLoading(true);
      setCharError("");
      const params = new URLSearchParams();
      if (query.trim()) {
        params.set("q", query.trim());
        params.set("limit", "15");
      }
      const url = `${API_BASE}/characters${
        params.toString() ? `?${params.toString()}` : ""
      }`;
      const res = await fetch(url);
      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || `HTTP ${res.status}`);
      }
      const data = await res.json();
      setExactMatch(data.exact_match || null);
      const list = Array.isArray(data.items) ? data.items : [];
      setCharacters(list);

      if (list.length > 0) {
        const matchedByName = preferredName
          ? list.find((c) => c.name === preferredName)
          : null;
        handleSelectCharacter(matchedByName || data.exact_match || list[0]);
      } else {
        setSelectedCharacter(null);
        setRelations([]);
      }
    } catch (err) {
      setCharError(err.message || "Ошибка загрузки персонажей");
    } finally {
      setCharLoading(false);
    }
  };

  const handleSelectCharacter = async (character) => {
    if (!character) return;
    setSelectedCharacter(character);
    setRelations([]);
    try {
      const res = await fetch(
        `${API_BASE}/characters/${encodeURIComponent(character.name)}/relations`
      );
      if (res.ok) {
        const data = await res.json();
        setRelations(Array.isArray(data.relations) ? data.relations : []);
      }
    } catch {

    }
  };

  const loadGraph = async (overrideMode, overrideChar) => {
    const modeToUse = overrideMode ?? graphMode;
    const charToUse = (overrideChar ?? neighborhoodChar).trim();
    try {
      setGraphLoading(true);
      setGraphError("");
      const params = new URLSearchParams({
        mode: modeToUse,
        max_nodes: String(maxNodes),
      });
      if (modeToUse === "neighborhood" && charToUse) {
        params.set("character", charToUse);
      }
      const res = await fetch(`${API_BASE}/graph?${params.toString()}`);
      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || `HTTP ${res.status}`);
      }
      const data = await res.json();
      setGraphData(data);
    } catch (err) {
      setGraphError(err.message || "Ошибка загрузки графа");
    } finally {
      setGraphLoading(false);
    }
  };

  const handleOpenCharacterFromGraph = (charName) => {
    setSearchQuery(charName);
    setActiveTab("characters");
    loadCharacters(charName, charName);
  };

  const handleAsk = async (e) => {
    e.preventDefault();
    if (!question.trim()) return;
    try {
      setRagLoading(true);
      setRagError("");
      setAnswer("");
      setRagContext("");
      const res = await fetch(`${API_BASE}/ask`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          query: question.trim(),
          include_context: includeContext,
        }),
      });
      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || `HTTP ${res.status}`);
      }
      const data = await res.json();
      setAnswer(data.answer || "Ответ пуст");
      setRagContext(data.context || "");
    } catch (err) {
      setRagError(err.message || "Ошибка запроса к модели");
    } finally {
      setRagLoading(false);
    }
  };

  useEffect(() => {
    loadHealth();
    loadCharacters("");
  }, []);

  useEffect(() => {
    if (activeTab === "graph") {
      loadGraph();
    }
  }, [activeTab, graphMode, maxNodes]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    loadCharacters(searchQuery);
  };

  return (
    <div className="app">
      <header className="topbar">
        <div>
          <h1>База знаний: аниме и видеоигры</h1>
          <p className="subtitle">Персонажи, граф связей и RAG-ассистент</p>
        </div>
        <div className="status-box">
          {health ? (
            <span className="status-ok">
              API: {health.status} · Персонажей: {health.characters_count}
            </span>
          ) : (
            <span className="status-err">
              API недоступен ({healthError || "проверьте порт 8000"})
            </span>
          )}
          <button type="button" className="btn-secondary" onClick={loadHealth}>
            Обновить статус
          </button>
        </div>
      </header>

      <nav className="tabs">
        <button
          type="button"
          className={activeTab === "characters" ? "tab active" : "tab"}
          onClick={() => setActiveTab("characters")}
        >
          Персонажи
        </button>
        <button
          type="button"
          className={activeTab === "graph" ? "tab active" : "tab"}
          onClick={() => setActiveTab("graph")}
        >
          Граф связей
        </button>
        <button
          type="button"
          className={activeTab === "rag" ? "tab active" : "tab"}
          onClick={() => setActiveTab("rag")}
        >
          Вопрос ассистенту
        </button>
      </nav>

      {activeTab === "characters" && (
        <section className="panel">
          <form className="search-row" onSubmit={handleSearchSubmit}>
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Поиск по имени, псевдониму, способностям или произведению..."
            />
            <button type="submit" className="btn-primary">
              Найти
            </button>
            <button
              type="button"
              className="btn-secondary"
              onClick={() => {
                setSearchQuery("");
                loadCharacters("");
              }}
            >
              Сбросить
            </button>
          </form>

          {charError && <div className="error-banner">{charError}</div>}
          {charLoading && <div className="info-banner">Загрузка персонажей...</div>}

          {exactMatch && (
            <div className="exact-banner">
              Точное совпадение: <strong>{exactMatch.name}</strong>
            </div>
          )}

          <div className="two-col">
            <div className="list-col">
              <h3>Найденные персонажи ({characters.length})</h3>
              {characters.length === 0 && !charLoading ? (
                <p className="muted">Ничего не найдено.</p>
              ) : (
                <ul className="char-list">
                  {characters.map((item, idx) => {
                    const isSelected =
                      selectedCharacter &&
                      (selectedCharacter.id === item.id ||
                        selectedCharacter.name === item.name);
                    return (
                      <li key={`${item.id || item.name}-${idx}`}>
                        <button
                          type="button"
                          className={isSelected ? "char-item active" : "char-item"}
                          onClick={() => handleSelectCharacter(item)}
                        >
                          <span className="char-name">{item.name}</span>
                          {item.work && (
                            <span className="char-meta">
                              {Array.isArray(item.work)
                                ? item.work.join(", ")
                                : item.work}
                            </span>
                          )}
                        </button>
                      </li>
                    );
                  })}
                </ul>
              )}
            </div>

            <div className="detail-col">
              {selectedCharacter ? (
                <div className="card">
                  <h2>{selectedCharacter.name}</h2>
                  <div className="fields-grid">
                    {[
                      ["Произведение", selectedCharacter.work],
                      ["Псевдонимы", selectedCharacter.aliases],
                      ["Пол", selectedCharacter.gender],
                      ["Возраст", selectedCharacter.age],
                      ["Раса", selectedCharacter.race],
                      ["Роль", selectedCharacter.role],
                      ["Происхождение", selectedCharacter.origin],
                      ["Статус", selectedCharacter.status],
                      ["Фракции", selectedCharacter.faction],
                      ["Локации", selectedCharacter.location],
                      ["Способности", selectedCharacter.abilities],
                      ["Оружие", selectedCharacter.weapons],
                      ["Родственники", selectedCharacter.relatives],
                      ["Знакомые", selectedCharacter.familiar],
                      ["Связанные", selectedCharacter.associates],
                    ]
                      .filter(([, val]) => {
                        if (!val) return false;
                        if (Array.isArray(val)) return val.length > 0;
                        return String(val).trim().length > 0;
                      })
                      .map(([label, val]) => (
                        <div className="field-row" key={label}>
                          <span className="field-label">{label}:</span>
                          <span className="field-value">
                            {Array.isArray(val) ? val.join(", ") : String(val)}
                          </span>
                        </div>
                      ))}
                  </div>

                  {selectedCharacter.body && (
                    <div className="body-block">
                      <h4>Описание</h4>
                      <pre className="body-text">{selectedCharacter.body}</pre>
                    </div>
                  )}

                  <div className="relations-block">
                    <h4>Связи на графе ({relations.length})</h4>
                    {relations.length === 0 ? (
                      <p className="muted">Связанные узлы не найдены.</p>
                    ) : (
                      <ul className="rel-list">
                        {relations.map((rel, i) => (
                          <li key={`${rel.name || rel.id || i}-${i}`}>
                            <strong>{rel.name || rel.id}</strong>
                            {rel.relation ? ` — ${rel.relation}` : ""}
                            {rel.type ? ` (${rel.type})` : ""}
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                </div>
              ) : (
                <div className="card muted">Выберите персонажа из списка слева.</div>
              )}
            </div>
          </div>
        </section>
      )}

      {activeTab === "graph" && (
        <section className="panel">
          <div className="graph-controls">
            <label>
              Режим:
              <select
                value={graphMode}
                onChange={(e) => setGraphMode(e.target.value)}
              >
                <option value="characters">Только персонажи</option>
                <option value="characters_and_works">
                  Персонажи + произведения
                </option>
                <option value="neighborhood">Окружение персонажа</option>
                <option value="all">Всё подряд</option>
              </select>
            </label>

            <label>
              Макс. узлов:
              <input
                type="number"
                min={10}
                max={500}
                step={10}
                value={maxNodes}
                onChange={(e) => setMaxNodes(Number(e.target.value) || 100)}
              />
            </label>

            {graphMode === "neighborhood" && (
              <label>
                Имя персонажа:
                <input
                  type="text"
                  value={neighborhoodChar}
                  onChange={(e) => setNeighborhoodChar(e.target.value)}
                  placeholder="Например: Челл"
                />
              </label>
            )}

            <label className="checkbox-label">
              <input
                type="checkbox"
                checked={showEdgeLabels}
                onChange={(e) => setShowEdgeLabels(e.target.checked)}
              />
              Подписи связей
            </label>

            <button
              type="button"
              className="btn-primary"
              onClick={() => loadGraph()}
            >
              Загрузить граф
            </button>
          </div>

          <div className="stats-bar">
            <span>Узлов показано: {graphData.nodes.length}</span>
            <span>Рёбер показано: {graphData.edges.length}</span>
            <span>Всего узлов в графе: {graphData.total_nodes}</span>
            <span>Всего рёбер в графе: {graphData.total_edges}</span>
          </div>

          {graphError && <div className="error-banner">{graphError}</div>}
          {graphLoading && <div className="info-banner">Загрузка графа...</div>}

          <GraphCanvas
            nodes={graphData.nodes || []}
            edges={graphData.edges || []}
            showEdgeLabels={showEdgeLabels}
            onOpenCharacterFromGraph={handleOpenCharacterFromGraph}
          />
        </section>
      )}

      {activeTab === "rag" && (
        <section className="panel">
          <form className="rag-form" onSubmit={handleAsk}>
            <textarea
              rows={3}
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Задайте вопрос по персонажам, их способностям, произведениям или связям..."
            />
            <div className="rag-actions">
              <label className="checkbox-label">
                <input
                  type="checkbox"
                  checked={includeContext}
                  onChange={(e) => setIncludeContext(e.target.checked)}
                />
                Показать найденный контекст
              </label>
              <button type="submit" className="btn-primary" disabled={ragLoading}>
                {ragLoading ? "Думаю..." : "Спросить"}
              </button>
            </div>
          </form>

          {ragError && <div className="error-banner">{ragError}</div>}

          {answer && (
            <div className="card">
              <h3>Ответ ассистента</h3>
              <p className="answer-text">{answer}</p>
            </div>
          )}

          {includeContext && ragContext && (
            <div className="card">
              <h3>Контекст из базы знаний</h3>
              <pre className="body-text">{ragContext}</pre>
            </div>
          )}
        </section>
      )}
    </div>
  );
}