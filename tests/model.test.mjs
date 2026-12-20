import test from 'node:test';
import assert from 'node:assert/strict';
import {optionsFor, formatCell, previousDates} from '../web/model.mjs';
test('additional areas can be selected; fabricated keys fall back',()=>{
  assert.equal(optionsFor({one:{},two:{},added:{}},'added','two'),'added');
  assert.equal(optionsFor({one:{},two:{}},'toString','two'),'two');
});
test('withheld, publishable zero and caution are distinguishable',()=>{
  assert.equal(formatCell([null,'F'],'%'),'Unavailable [F]');
  assert.equal(formatCell([0,'E'],'%'),'0.0% [E]');
  assert.equal(formatCell([27.1,'A'],'$/hour'),'CA$27.10/h [A]');
});
test('seasonal comparisons select the same month or quarter',()=>{
  assert.deepEqual(previousDates({'2026-04':1,'2026-01':1,'2025-04':1},'2026-04',true),['2025-04']);
});

import {matchingRegions} from '../web/model.mjs';
test('region finder uses full snapshot labels and tolerates accents and punctuation',()=>{
  const labels = [['01',"St. John's · Newfoundland and Labrador"],['10','Gaspésie-Îles-de-la-Madeleine · Quebec']];
  assert.deepEqual(matchingRegions(labels,'québec gaspesie iles'),[labels[1]]);
  assert.deepEqual(matchingRegions(labels,"st john's"),[labels[0]]);
  assert.deepEqual(matchingRegions(labels,'  '),labels);
  assert.deepEqual(matchingRegions(labels,'other'),[]);
});
