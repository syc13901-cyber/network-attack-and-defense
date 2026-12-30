import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const m = require('D:/forcollege/wlgfjs/复习网站/assets/vendor/marked.umd.js');
console.log('marked type', typeof m, 'keys', Object.keys(m).slice(0, 20), 'parse', typeof m.parse);
const sample = ['**bold**', '', '- a', '- b', '', '|A|B|', '|-|-|', '|1|2|', '', '```js', 'let x=1;', '```'].join('\n');
const out = m.parse(sample, {gfm: true, breaks: true});
console.log(out.slice(0, 800));
