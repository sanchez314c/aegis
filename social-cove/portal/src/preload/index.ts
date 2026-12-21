/**
 * Preload — the ONLY bridge between the isolated renderer and main.
 * Exposes `window.cove` with a typed invoke passthrough and platform info.
 * Nothing else is exposed. No Node, no raw ipcRenderer.
 */
import { contextBridge, ipcRenderer } from 'electron'

contextBridge.exposeInMainWorld('cove', {
  invoke: (channel: string, ...args: unknown[]) => ipcRenderer.invoke(channel, ...args),
  platform: process.platform,
})
