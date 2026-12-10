import { describe, expect, it } from 'vitest';
import { resolveTheme } from './theme';
describe('theme', () => {
  it('respects saved choice', () => expect(resolveTheme('light', true)).toBe('light'));
  it('uses system preference', () => expect(resolveTheme(null, true)).toBe('dark'));
  it('ignores invalid values', () => expect(resolveTheme('invalid', false)).toBe('light'));
});
