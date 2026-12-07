'use client';
import { setLandUnit, useLandUnit } from '@/lib/landUnit';

/** Two-way switch: Tareas / Hectáreas. */
export default function LandUnitToggle() {
  const u = useLandUnit();
  return (
    <span className="unitseg" role="group" aria-label="Unidad de medida del terreno">
      <button aria-pressed={u === 'tareas'} onClick={() => setLandUnit('tareas')}>Tareas</button>
      <button aria-pressed={u === 'ha'} onClick={() => setLandUnit('ha')}>Hectáreas</button>
    </span>
  );
}
