'use client';
// Land unit for large properties: tareas (the Dominican standard, 1 tarea = 628.86 m²) or hectares.
// The choice is remembered in this browser and shared by every screen.
import { useSyncExternalStore } from 'react';

export type LandUnit = 'tareas' | 'ha';
const KEY = 'milo.landUnit';
const subs = new Set<() => void>();
let current: LandUnit | null = null;

export const getLandUnit = (): LandUnit => {
  if (current) return current;
  if (typeof window === 'undefined') return 'tareas';
  try { current = localStorage.getItem(KEY) === 'ha' ? 'ha' : 'tareas'; } catch { current = 'tareas'; }
  return current;
};
export const setLandUnit = (u: LandUnit) => {
  current = u;
  try { localStorage.setItem(KEY, u); } catch { /* private mode */ }
  subs.forEach(f => f());
};
export const useLandUnit = () => useSyncExternalStore(
  f => { subs.add(f); return () => { subs.delete(f); }; }, getLandUnit, () => 'tareas' as LandUnit);
