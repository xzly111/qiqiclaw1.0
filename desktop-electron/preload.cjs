const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('electronAPI', {
  win: {
    minimize: () => ipcRenderer.send('win:minimize'),
    maximize: () => ipcRenderer.send('win:maximize'),
    close: () => ipcRenderer.send('win:close'),
  },
  store: {
    get: (key) => ipcRenderer.invoke('store:get', key),
    set: (key, value) => ipcRenderer.invoke('store:set', key, value),
    delete: (key) => ipcRenderer.invoke('store:delete', key),
  },
  backend: {
    getState: () => ipcRenderer.invoke('backend:state'),
    restart: () => ipcRenderer.invoke('backend:restart'),
    onStateChange: (callback) => {
      ipcRenderer.on('backend:state', (_event, state) => callback(state));
    },
  },
  chat: {
    send: (message, history) => ipcRenderer.invoke('chat:send', message, history),
    stream: (opts) => ipcRenderer.invoke('chat:stream', opts),
    cancel: (opts) => ipcRenderer.invoke('chat:cancel', opts),
    onChunk: (requestId, callback) => {
      const channel = `chat:chunk:${requestId}`;
      const handler = (_event, chunk) => {
        callback(null, chunk);
        if (chunk.done || chunk.error) {
          ipcRenderer.removeListener(channel, handler);
        }
      };
      ipcRenderer.on(channel, handler);
    },
  },
  api: {
    request: (config) => ipcRenderer.invoke('api:request', config),
  },
});
