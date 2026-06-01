const { app, BrowserWindow, ipcMain, dialog, Menu, shell } = require('electron');
const path = require('path');
const { spawn, execSync } = require('child_process');
const http = require('http');
const fs = require('fs');

const LOG = path.join(require('os').homedir(), '.qiqiclaw', 'desktop-startup.log');
function log(msg) {
  try { fs.appendFileSync(LOG, '[' + new Date().toISOString() + '] ' + msg + '\n'); } catch(e) {}
}
log('Electron start');

app.commandLine.appendSwitch('lang', 'zh-CN');
app.commandLine.appendSwitch('enable-gpu-rasterization');
app.commandLine.appendSwitch('enable-zero-copy');

const BACKEND_PORT = 9119;
const BACKEND_HOST = '127.0.0.1';
const STARTUP_TIMEOUT_MS = 20000;

let mainWindow = null;
let backendProcess = null;

const gotSingleInstanceLock = app.requestSingleInstanceLock();
if (!gotSingleInstanceLock) {
  app.quit();
} else {
  app.on('second-instance', () => {
    if (mainWindow) { if (mainWindow.isMinimized()) mainWindow.restore(); mainWindow.show(); mainWindow.focus(); }
  });
}

function findQiqiclawCommand() {
  const home = process.env.HOME || '/home/' + process.env.USER;
  for (const c of [process.env.QIQICLAW_BIN, home + '/.local/bin/qiqiclaw', '/usr/local/bin/qiqiclaw', '/usr/bin/qiqiclaw'].filter(Boolean)) {
    try { fs.accessSync(c, fs.constants.X_OK); return c; } catch {}
  }
  try { return execSync('which qiqiclaw', {encoding:'utf-8'}).trim() || null; } catch { return null; }
}

function checkHealth() {
  return new Promise(r => {
    const req = http.get({hostname:BACKEND_HOST, port:BACKEND_PORT, path:'/api/status', timeout:1500}, res => {
      let b=''; res.on('data',c=>b+=c); res.on('end',()=>{try{JSON.parse(b);r(true)}catch{r(false)}});
    });
    req.on('error',()=>r(false)); req.on('timeout',()=>{req.destroy();r(false)});
  });
}

async function startBackend() {
  if (await checkHealth()) { log('[bk] Reusing'); return true; }
  const bin = findQiqiclawCommand();
  if (!bin) { dialog.showErrorBox('Error','qiqiclaw not found.\nSee: '+LOG); return false; }
  log('[bk] Starting: '+bin);
  backendProcess = spawn(bin, ['dashboard','--port',String(BACKEND_PORT),'--no-open','--tui'], {stdio:['ignore','pipe','pipe'], env:{...process.env}});
  backendProcess.stderr.on('data', d => log('[bk] '+d.toString().trim()));
  backendProcess.on('exit', () => { backendProcess = null; });
  const t = Date.now();
  while (Date.now()-t < STARTUP_TIMEOUT_MS) {
    if (await checkHealth()) break;
    await new Promise(r => setTimeout(r, 250));
  }
  if (!await checkHealth()) { dialog.showErrorBox('Error','Backend timeout.\nSee: '+LOG); return false; }
  log('[bk] READY'); return true;
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width:1400, height:900, minWidth:1000, minHeight:600,
    show:false, autoHideMenuBar:true, title:'QiQi Claw', frame:false,
    backgroundColor:'#f5f6f7',
    webPreferences:{ preload:path.join(__dirname,'preload.cjs'), nodeIntegration:false, contextIsolation:true, sandbox:false, backgroundThrottling:false }
  });
  mainWindow.loadURL('http://'+BACKEND_HOST+':'+BACKEND_PORT);
  mainWindow.once('ready-to-show', () => mainWindow.show());
  mainWindow.webContents.on('render-process-gone', (ev, details) => {
    log('[win] crash: '+details.reason);
    if (mainWindow && !mainWindow.isDestroyed()) setTimeout(() => mainWindow.loadURL('http://'+BACKEND_HOST+':'+BACKEND_PORT), 1000);
  });
}

if (gotSingleInstanceLock) {
  app.whenReady().then(async () => {
    Menu.setApplicationMenu(null);
    if (!await startBackend()) { app.quit(); return; }
    createWindow();
  });
}

ipcMain.on('win:minimize', () => { if(mainWindow) mainWindow.minimize(); });
ipcMain.on('win:maximize', () => { if(mainWindow) { mainWindow.isMaximized() ? mainWindow.unmaximize() : mainWindow.maximize(); } });
ipcMain.on('win:close', () => { if(mainWindow) mainWindow.close(); });


app.on('window-all-closed', () => { if(backendProcess) try{backendProcess.kill()}catch{}; if(process.platform!=='darwin') app.quit(); });
