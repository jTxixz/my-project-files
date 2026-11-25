(() => {
  "use strict";
  const W = 91,
    H = 48;
  const canvas = document.getElementById("bouquet");
  const scene = document.getElementById("scene");
  const particles = document.getElementById("particles");
  const palette = {
    rose: ["#571e38", "#842743", "#b33250", "#dc4e69", "#f17b8e", "#ffb1bc"],
    lily: ["#87716f", "#b5a39d", "#e8d8ce", "#fff0dd", "#fff7e9", "#e6b95f"],
    leaf: ["#123c35", "#185446", "#246d4f", "#39835b", "#6ca26b"],
    stem: ["#235740", "#33724d", "#52875a"],
    ribbon: ["#873d62", "#b35478", "#dc7798", "#f1a3b7"],
    bud: ["#61223c", "#a63252", "#e26980"],
  };
  let seed = 7;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 4294967296;
  };
  const pick = (a) => a[Math.floor(rand() * a.length)];
  const makeGrid = () =>
    Array.from({ length: H }, () =>
      Array.from({ length: W }, () => ({ ch: " ", color: "", z: -1 })),
    );
  let grid;
  function put(x, y, ch, color, z = 1) {
    x = Math.round(x);
    y = Math.round(y);
    if (x < 0 || x >= W || y < 0 || y >= H || ch === " ") return;
    if (z >= grid[y][x].z) grid[y][x] = { ch, color, z };
  }
  const line = (x0, y0, x1, y1, chars, colors, z = 1) => {
    const n = Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0));
    for (let i = 0; i <= n; i++) {
      const t = n ? i / n : 0;
      put(
        x0 + (x1 - x0) * t,
        y0 + (y1 - y0) * t,
        chars[Math.floor(t * (chars.length - 1))],
        colors[Math.floor(t * (colors.length - 1))],
        z,
      );
    }
  };
  function leaf(x, y, len, angle, shade = 0) {
    const dx = Math.cos(angle),
      dy = Math.sin(angle),
      nx = -dy,
      ny = dx;
    const steps = Math.ceil(len * 1.5);
    for (let i = 0; i <= steps; i++) {
      const t = i / steps,
        width = Math.sin(Math.PI * t) * len * 0.22;
      for (let j = -3; j <= 3; j++) {
        const v = j / 3,
          px = x + dx * len * t + nx * width * v,
          py = y + dy * len * t + ny * width * v;
        const edge = Math.abs(v) > 0.72,
          mid = Math.abs(v) < 0.22;
        const ch = edge
          ? t < 0.12 || t > 0.9
            ? "."
            : ":"
          : mid
            ? "%"
            : Math.abs(v) < 0.5
              ? "*"
              : "+";
        put(
          px,
          py,
          ch,
          palette.leaf[
            Math.min(palette.leaf.length - 1, shade + (mid ? 2 : edge ? 0 : 1))
          ],
          1.5,
        );
      }
    }
    line(
      x,
      y,
      x + dx * len,
      y + dy * len,
      [":", "-", "+"],
      palette.leaf.slice(1, 4),
      1.7,
    );
  }
  function rose(cx, cy, rx, ry, variant = 0) {
    const rotation = variant * 0.41;
    const colors = palette.rose;
    for (let yy = -ry; yy <= ry; yy++)
      for (let xx = -rx; xx <= rx; xx++) {
        const X = xx / rx,
          Y = yy / ry,
          r = Math.hypot(X, Y),
          a = Math.atan2(Y, X) - rotation;
        const contour =
          1 +
          0.13 * Math.sin(5 * a + variant) +
          0.07 * Math.sin(9 * a - variant * 0.6);
        if (r > contour) continue;
        const curl = Math.sin(7 * a + 8 * r + variant),
          spiral = Math.sin(a * 3 - r * 12 + variant);
        let ch, colorIdx;
        if (r < 0.22) {
          ch = ["@", "%", "#"][Math.floor((r * 14 + variant) % 3)];
          colorIdx = 5;
        } else if (r < 0.46) {
          ch = curl > 0.35 ? "@" : spiral > 0 ? "%" : "#";
          colorIdx = 3 + Math.floor(rand() * 3);
        } else if (r < 0.76) {
          ch = curl > 0.42 ? "#" : curl > -0.18 ? "*" : "+";
          colorIdx = 2 + Math.floor((1 - r) * 3);
        } else {
          ch = curl > 0.2 ? "+" : curl > -0.55 ? "=" : "-";
          colorIdx = Math.max(0, Math.floor((1 - r) * 7));
        }
        if (rand() < 0.08 && r > 0.55) ch = ":";
        put(cx + xx, cy + yy, ch, colors[Math.min(5, colorIdx)], 3);
      }
    // Inner spiral catches the eye as the curled center of the rose.
    for (let t = 0; t < 15; t++) {
      const a = t * 0.48 + variant,
        r = 0.18 + t * 0.024;
      put(
        cx + Math.cos(a) * rx * r,
        cy + Math.sin(a) * ry * r,
        ["@", "%", "#", "*"][t % 4],
        colors[4 + (t % 2)],
        3.5,
      );
    }
  }
  function lily(cx, cy, rx, ry, variant = 0) {
    const petals = 6;
    // Pointed, overlapping trumpet petals are built from character-filled lobes.
    for (let p = 0; p < petals; p++) {
      const a = variant * 0.34 + (p * Math.PI * 2) / petals;
      const ux = Math.cos(a),
        uy = Math.sin(a),
        vx = -uy,
        vy = ux;
      for (let t = 0; t <= 30; t++) {
        const q = t / 30,
          reach = rx * (0.3 + 0.72 * q),
          width = ry * (0.08 + 0.34 * Math.sin(Math.PI * q));
        for (let s = -5; s <= 5; s++) {
          const v = s / 5,
            xx = cx + ux * reach + vx * width * v,
            yy = cy + uy * ((reach * ry) / rx) + vy * ((width * ry) / rx) * v;
          const edge = Math.abs(v) > 0.74,
            centerline = Math.abs(v) < 0.18;
          const ch = edge
            ? q > 0.84
              ? "+"
              : ":"
            : centerline
              ? q > 0.35
                ? "*"
                : "="
              : q > 0.75
                ? "+"
                : "-";
          const idx = q > 0.8 ? 3 : centerline ? 4 : Math.abs(v) < 0.5 ? 2 : 1;
          put(xx, yy, ch, palette.lily[idx], 2.4 + p * 0.001);
        }
      }
    }
    // Warm throat and fine stamens.
    for (let i = 0; i < 14; i++) {
      const a = i * 2.4,
        r = 0.1 + (i % 5) * 0.09;
      put(
        cx + Math.cos(a) * rx * r,
        cy + Math.sin(a) * ry * r,
        ["*", "+", "o"][i % 3],
        i % 3 === 0 ? palette.lily[5] : palette.lily[4],
        4,
      );
    }
    for (let i = 0; i < 3; i++) {
      const a = variant + i * 2.1,
        ex = cx + Math.cos(a) * rx * 0.42,
        ey = cy + Math.sin(a) * ry * 0.38;
      line(
        cx,
        cy,
        ex,
        ey,
        ["-", "=", ":"],
        [palette.lily[5], palette.lily[5], palette.lily[4]],
        4.2,
      );
      put(ex, ey, ["*", "o", "+"][i], palette.lily[5], 4.5);
    }
  }
  const compositions = [
    {
      flowers: [
        [-15, 15, "r", 7, 4],
        [-6, 11, "l", 8, 5],
        [4, 15, "r", 8, 5],
        [15, 12, "r", 7, 4],
        [23, 17, "l", 7, 4],
        [-25, 21, "r", 6, 4],
        [-4, 23, "r", 6, 4],
        [12, 23, "l", 7, 4],
        [25, 25, "r", 5, 4],
      ],
      sway: 0,
    },
    {
      flowers: [
        [-19, 17, "l", 7, 4],
        [-10, 12, "r", 7, 5],
        [1, 14, "r", 8, 5],
        [12, 11, "l", 7, 5],
        [22, 17, "r", 7, 4],
        [-25, 23, "r", 5, 4],
        [-4, 23, "l", 6, 4],
        [9, 23, "r", 6, 4],
        [25, 25, "r", 5, 4],
      ],
      sway: 1,
    },
    {
      flowers: [
        [-21, 18, "r", 6, 4],
        [-11, 13, "l", 7, 5],
        [0, 17, "r", 8, 5],
        [11, 12, "r", 7, 5],
        [21, 19, "l", 7, 4],
        [-3, 24, "r", 6, 4],
        [13, 25, "r", 6, 4],
        [-26, 24, "l", 5, 4],
        [3, 10, "r", 5, 4],
      ],
      sway: 2,
    },
  ];
  let composition = 0;
  function draw() {
    seed = 1337 + composition * 7919;
    grid = makeGrid();
    const flowers = compositions[composition].flowers;
    // Nine arcing stems emerge from the tied bunch.
    flowers.forEach((f, i) => {
      const [ox, fy, type, rx, ry] = f,
        x = 45 + ox,
        y = fy;
      const sway = (composition - 1) * 0.7;
      const endX = 45 + ox * 0.25 + sway,
        endY = 40 + (i % 3) * 0.35;
      for (let s = 0; s < 34; s++) {
        const t = s / 33,
          bend = Math.sin(t * Math.PI) * ((x - endX) * 0.12);
        put(
          endX + (x - endX) * t + bend,
          endY + (y + 2 - endY) * t,
          ["|", "/", "\\", ":"][i % 4],
          palette.stem[(i + s) % 3],
          0.7,
        );
      }
      if (i % 2 === 0)
        leaf(
          45 + ox * 0.2,
          34 + (i % 3),
          8 + ((i * 3) % 4),
          ox < 0 ? 2.75 : 0.4,
          0,
        );
      if (i % 3 === 1)
        leaf(45 + ox * 0.18, 31 + (i % 4), 7, ox < 0 ? 3.55 : -0.6, 1);
    });
    // Outward sprays of long leaves create the triangular silhouette.
    [
      [32, 31, 12, -0.42],
      [58, 32, 13, 3.55],
      [36, 35, 10, 2.8],
      [54, 35, 10, 0.25],
      [40, 29, 9, 4.0],
      [50, 30, 10, -1.0],
      [29, 27, 9, 3.4],
      [61, 27, 9, -0.25],
    ].forEach((v) => leaf(...v));
    // Small rose buds sit at the outer edge and between the larger blooms.
    [
      [22, 20],
      [67, 21],
      [38, 9],
      [53, 8],
    ].forEach(([x, y], i) => {
      line(
        x,
        y + 3,
        45 + (x - 45) * 0.3,
        39,
        ["/", "|", "\\"],
        palette.stem,
        1,
      );
      put(x, y, "@", palette.bud[2], 2.6);
      put(x - 1, y + 1, "<", palette.bud[1], 2.5);
      put(x + 1, y + 1, ">", palette.bud[0], 2.5);
    });
    flowers.forEach((f, i) => {
      const [ox, y, type, rx, ry] = f;
      if (type === "r") rose(45 + ox, y, rx, ry, i + composition);
      else lily(45 + ox, y, rx, ry, i + composition);
    });
    // Tie band and soft ASCII bow, with the stems continuing below it.
    for (let x = 38; x <= 52; x++) {
      const edge = x === 38 || x === 52;
      for (let y = 39; y <= 41; y++)
        put(
          x,
          y,
          edge ? "*" : (x + y) % 3 === 0 ? "=" : "-",
          palette.ribbon[(x + y) % 4],
          5,
        );
    }
    for (let i = 0; i < 8; i++) {
      const t = i / 7;
      put(
        45 - 2 - i,
        39 - Math.round(Math.sin(t * Math.PI) * 2),
        i % 2 ? "\\" : "/",
        palette.ribbon[2],
        5.5,
      );
      put(
        45 + 2 + i,
        39 - Math.round(Math.sin(t * Math.PI) * 2),
        i % 2 ? "/" : "\\",
        palette.ribbon[2],
        5.5,
      );
    }
    put(45, 39, "@", palette.ribbon[3], 6);
    for (let i = 0; i < 9; i++) {
      const x = 39 + i * 1.5;
      line(x, 42, 45 + (x - 45) * 0.12, 47, ["|", ":", "/"], palette.stem, 1.2);
    }
    render();
  }
  function render() {
    canvas.replaceChildren();
    for (let y = 0; y < H; y++) {
      const row = document.createElement("span");
      row.className = "row";
      row.style.animationDelay = `${y * 18}ms`;
      let run = "",
        last = "";
      const flush = () => {
        if (!run) return;
        const s = document.createElement("span");
        s.style.color = last || "transparent";
        s.textContent = run;
        row.appendChild(s);
        run = "";
      };
      for (let x = 0; x < W; x++) {
        const cell = grid[y][x],
          col = cell.color;
        if (run && col !== last) flush();
        if (!run) last = col;
        run += cell.ch;
      }
      flush();
      canvas.appendChild(row);
    }
  }
  function burst(count = 12) {
    for (let i = 0; i < count; i++) {
      const p = document.createElement("span");
      p.className = "particle";
      p.textContent = ["♥", "·", "✦", "+"][Math.floor(Math.random() * 4)];
      p.style.left = `${18 + Math.random() * 64}%`;
      p.style.bottom = `${15 + Math.random() * 28}%`;
      p.style.setProperty("--duration", `${5 + Math.random() * 6}s`);
      p.style.setProperty("--drift", `${Math.random() * 100 - 50}px`);
      p.style.setProperty("--alpha", `${0.2 + Math.random() * 0.35}`);
      p.style.fontSize = `${8 + Math.random() * 9}px`;
      particles.appendChild(p);
      p.addEventListener("animationend", () => p.remove(), { once: true });
    }
  }
  function bloom() {
    scene.classList.remove("blooming", "sway");
    void scene.offsetWidth;
    scene.classList.add("blooming", "sway");
    burst(9);
    setTimeout(() => scene.classList.remove("blooming", "sway"), 1300);
  }
  document.getElementById("bloom").addEventListener("click", bloom);
  document.getElementById("hearts").addEventListener("click", () => burst(24));
  document.getElementById("shuffle").addEventListener("click", () => {
    composition = (composition + 1) % compositions.length;
    draw();
    bloom();
  });
  draw();
  // Quiet background motes, replenished occasionally so the scene stays airy.
  setInterval(() => {
    if (document.hidden) return;
    if (particles.childElementCount < 7) burst(1);
  }, 1900);
})();
