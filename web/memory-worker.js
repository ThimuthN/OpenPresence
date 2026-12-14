import {suggest} from './memory-rank.js';

self.onmessage = ({data}) => {
  const {text,facts,focus} = data;
  self.postMessage(suggest(text,facts,focus));
};
