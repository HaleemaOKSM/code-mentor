import {defineConfig} from 'vite';
const proxy={'/ollama':{target:'http://127.0.0.1:11434',changeOrigin:true,rewrite:p=>p.replace(/^\/ollama/,'')}};
export default defineConfig({server:{host:'127.0.0.1',proxy},preview:{host:'127.0.0.1',proxy}});
