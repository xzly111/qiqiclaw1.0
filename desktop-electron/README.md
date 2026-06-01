# QiQi Claw Desktop — Electron 壳 (v2.0.0)

从 QiQi-Claw-Desktop-v3-Marvis.AppImage 提取的 Electron 包装器源文件。

## 文件说明

| 文件 | 用途 |
|------|------|
| `main.cjs` (95行) | Electron 主进程：启动 qiqiclaw dashboard → 加载 BrowserWindow |
| `preload.cjs` (39行) | IPC 桥接：暴露 electronAPI (win/store/backend/chat/fs) |
| `package.json` | v2.0.0 "Marvis 风格桌面管理客户端" |
| `AppRun` | AppImage 启动脚本 (XWayland, --no-sandbox) |
| `qiqiclaw-desktop.desktop` | Linux 桌面入口 |
| `index.html` | Web 前端入口（含侧边栏 CSS 修复 + FS proxy） |

## 工作原理

```
AppImage 启动
  → AppRun 执行 electron 主进程 (main.cjs)
    → subprocess: qiqiclaw dashboard --port 9119 --no-open --tui
    → BrowserWindow.loadURL('http://127.0.0.1:9119')
      → web_server.py 返回 qiqiqiclaw_cli/web_dist/index.html
```

## 构建为 AppImage

需要 electron-builder 打包工具链。关键依赖: electron-store ^8.1.0
