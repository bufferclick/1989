// Standalone CLI; no node_modules or network required.
import {handbook} from './book.mjs';
process.stdout.write((await handbook()).text);
