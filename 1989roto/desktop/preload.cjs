'use strict';
const {contextBridge, ipcRenderer}=require('electron');
contextBridge.exposeInMainWorld('studio',Object.freeze({project:(action,fields)=>ipcRenderer.invoke('project',action,fields)}));
