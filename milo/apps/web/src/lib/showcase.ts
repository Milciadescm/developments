// Real listings Milo publishes on behalf of their owners while the live database fills up.
// Unlike the demo inventory these are not illustrative: the facts and photos come from the owner.
import type { Listing } from './types';

const ACRE = 4046.86;

export const SHOWCASE: Listing[] = [
  {
    id: 'finca-aguacate-barahona',
    kind: 'sale',
    title: 'Finca de aguacates con vista al mar',
    description:
      'Sesenta y tres acres (25.5 ha) sobre una loma a 350 m del nivel del mar, 5 km tierra adentro de Paraíso, Barahona. ' +
      'Veintiséis de esos acres miran al Caribe sin nada por delante. Título de propiedad en pleno dominio (fee simple), ' +
      'pozo de agua dulce, un río en el lindero y acceso por caminos públicos desde dos lados. ' +
      'La finca tiene 10,000 árboles de aguacate en producción que no se cuentan en el precio: se paga solo la tierra, a menos de US$4 el metro cuadrado.\n\n' +
      'Datos declarados por el propietario. Antes de la promesa de compraventa, la debida diligencia confirma título, deslinde, cargas y gravámenes.',
    price: 995000,
    currency: 'USD',
    period: 'total',
    beds: null,
    baths: null,
    area: Math.round(63 * ACRE),
    parking: null,
    sector: 'Paraíso',
    city: 'Barahona',
    lat: 18.012,
    lng: -71.19,
    attributes: { type: 'Finca', acres: 63, ocean_view_acres: 26, elevation_m: 350, trees: 10000 },
    highlights: [
      '26 de los 63 acres con vista abierta al mar',
      'Loma a 350 m sobre el mar, a 5 km de la costa',
      'Título en pleno dominio (fee simple)',
      'Pozo de agua dulce y río en el lindero',
      'Acceso por caminos públicos desde dos lados',
      '10,000 aguacates en producción, fuera del precio',
    ],
    titleVerified: false,
    photos: [
      '/listings/finca-aguacate-barahona/vista-al-mar.jpg',
      '/listings/finca-aguacate-barahona/ubicacion-costa.jpg',
      '/listings/finca-aguacate-barahona/cerro-y-mar.jpg',
      '/listings/finca-aguacate-barahona/huerto-valle.jpg',
      '/listings/finca-aguacate-barahona/aguacates.jpg',
      '/listings/finca-aguacate-barahona/camino-interno.jpg',
      '/listings/finca-aguacate-barahona/cosecha.jpg',
      '/listings/finca-aguacate-barahona/campamento.jpg',
      '/listings/finca-aguacate-barahona/acceso.jpg',
    ],
    badge: 'Vista al mar',
  },
];
