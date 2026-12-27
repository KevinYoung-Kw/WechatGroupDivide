import { test } from 'node:test';
import assert from 'node:assert/strict';
import { calculateLayout } from '../src/layoutCalculator.js';

const rows = [[1, 1], [1, 2], [2, 2], [2, 3], [3, 3], [1, 3, 3], [2, 3, 3], [3, 3, 3]];
for (const [index, counts] of rows.entries()) {
  const members = index + 2;
  test(`${members} 人：行居中、从左到右、等宽且不越界`, () => {
    const parts = calculateLayout(String(members));
    assert.equal(parts.length, members);
    const width = 1 / Math.max(...counts);
    const height = 1 / counts.length;
    let i = 0;
    for (const [row, count] of counts.entries()) {
      for (let col = 0; col < count; col++) {
        const p = parts[i++];
        assert.equal(p.width, width);
        assert.equal(p.height, height);
        assert.ok(Math.abs(p.x - ((1 - count * width) / 2 + col * width)) < 1e-12);
        assert.equal(p.y, row * height);
        assert.ok(p.x >= 0 && p.y >= 0 && p.x + width <= 1 && p.y + height <= 1);
      }
    }
  });
}
