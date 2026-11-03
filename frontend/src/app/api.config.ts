// Replaced at build time with `ng build --define TK3_API_URL='"https://..."'` (see render.yaml)
declare const TK3_API_URL: string | undefined;

export const API_URL = typeof TK3_API_URL === 'string' ? TK3_API_URL : 'http://localhost:8000';
