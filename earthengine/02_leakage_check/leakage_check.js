// =====================================================================
// STEP 2 — Leakage check for the "pre-fire" AlphaEarth embedding
//
// Question: does the year-before embedding (t-1) already "see" the fire?
//
// For each forest fire (ignition year t, 2019–2024) we compare pixels
// INSIDE the perimeter with a forest RING 0.5–2.5 km outside it:
//
//   simPre  = dot(embedding t-1, embedding t-2)  -> change BEFORE the fire
//   simFire = dot(embedding t,   embedding t-1)  -> change ACROSS the fire
//
//   leak       = simPre_ring  - simPre_in    (should be ~0, no trend with ignition date)
//   fireSignal = simFire_ring - simFire_in   (positive control: should be clearly > 0)
//
// If the t-1 layer used imagery from after Jan 1 of year t, early-season
// fires would show leak > 0 while late-season fires would not.
// Embeddings are unit-length, so the dot product = cosine similarity.
// =====================================================================

var START_YEAR = 2019;   // t-2 must exist; AlphaEarth starts in 2017
var END_YEAR = 2024;     // last AlphaEarth year in Earth Engine
var MIN_FOREST_FRAC = 0.5;
var SCALE = 60;          // screening scale; enough for fire-level means

// ---------- Regions (same as step 1) ----------
var ca = ee.FeatureCollection('TIGER/2018/States').filter(ee.Filter.eq('NAME', 'California'));
var aznm = ee.FeatureCollection('EPA/Ecoregions/2013/L3').filter(ee.Filter.inList('us_l3code', ['23', 23]));
var caGeom = ca.geometry();
var aznmGeom = aznm.geometry();
var studyGeom = caGeom.union(aznmGeom, 1000);

// ---------- MTBS (same as step 1) ----------
var mtbs = ee.FeatureCollection('USFS/GTAC/MTBS/burned_area_boundaries/v1');
var addInfo = function (f) {
  var date = ee.String(f.get('Event_ID')).slice(-8);
  var d = ee.Date.parse('yyyyMMdd', date);
  return f.set({
    year: ee.Number.parse(date.slice(0, 4)),
    month: ee.Number.parse(date.slice(4, 6)),
    doy: d.getRelative('day', 'year').add(1),
    ig_date: d.format('YYYY-MM-dd'),
    area_ha: ee.Number(f.get('BurnBndAc')).multiply(0.404686)
  });
};

// All burns of any type, used to mask earlier/overlapping burns
var allBurn = mtbs.filterBounds(studyGeom).map(addInfo);

var fires = allBurn
  .filter(ee.Filter.inList('Incid_Type', ['Wildfire', 'Wildland Fire Use']))
  .filter(ee.Filter.rangeContains('year', START_YEAR, END_YEAR))
  .map(function (f) {
    var c = f.geometry().centroid(100);
    var region = ee.Algorithms.If(caGeom.contains(c, 100), 'CA',
      ee.Algorithms.If(aznmGeom.contains(c, 100), 'AZNM', 'other'));
    return f.set('region', region);
  })
  .filter(ee.Filter.neq('region', 'other'));

var evc = ee.ImageCollection('LANDFIRE/Vegetation/EVC/v1_4_0').mosaic().select('EVC');
var forest = evc.gte(101).and(evc.lte(109));

var forestFires = forest.rename('forest_frac').reduceRegions({
  collection: fires,
  reducer: ee.Reducer.mean().setOutputs(['forest_frac']),
  scale: 90,
  tileScale: 4
}).filter(ee.Filter.gte('forest_frac', MIN_FOREST_FRAC));

// ---------- Embeddings ----------
var emb = ee.ImageCollection('GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL');
var embYear = function (y) {
  y = ee.Number(y);
  return emb.filterDate(ee.Date.fromYMD(y, 1, 1), ee.Date.fromYMD(y.add(1), 1, 1)).mosaic();
};
var dot = function (a, b) {
  return a.multiply(b).reduce(ee.Reducer.sum());
};
var reducer = ee.Reducer.mean().combine({reducer2: ee.Reducer.count(), sharedInputs: true});

// ---------- Per-fire computation ----------
var checkFire = function (f) {
  var y = ee.Number(f.get('year'));
  var g = f.geometry();

  var inside = g.buffer(-150, 30);                          // avoid edge pixels
  var outer = g.buffer(2500, 30);
  var ring = outer.difference(g.buffer(500, 30), 30);       // 0.5–2.5 km outside

  var nearby = allBurn.filterBounds(outer);
  // Burns in t-2 or t-1 change the embedding before this fire -> mask everywhere
  var priorBurns = ee.Image(0).byte().paint(
    nearby.filter(ee.Filter.rangeContains('year', y.subtract(2), y.subtract(1))), 1);
  // Other burns in year t -> mask from the ring
  var sameYearBurns = ee.Image(0).byte().paint(nearby.filter(ee.Filter.eq('year', y)), 1);

  var inMask = forest.and(priorBurns.not());
  var ringMask = inMask.and(sameYearBurns.not());

  var e0 = embYear(y);
  var e1 = embYear(y.subtract(1));
  var e2 = embYear(y.subtract(2));
  var sims = dot(e1, e2).rename('simPre').addBands(dot(e0, e1).rename('simFire'));

  var rIn = sims.updateMask(inMask).reduceRegion({
    reducer: reducer, geometry: inside, scale: SCALE, maxPixels: 1e10, tileScale: 8});
  var rRing = sims.updateMask(ringMask).reduceRegion({
    reducer: reducer, geometry: ring, scale: SCALE, maxPixels: 1e10, tileScale: 8});

  return ee.Feature(null, {
    Event_ID: f.get('Event_ID'),
    Incid_Name: f.get('Incid_Name'),
    region: f.get('region'),
    ig_date: f.get('ig_date'),
    year: y,
    month: f.get('month'),
    doy: f.get('doy'),
    area_ha: f.get('area_ha'),
    forest_frac: f.get('forest_frac'),
    simPre_in: rIn.get('simPre_mean'),
    simPre_ring: rRing.get('simPre_mean'),
    simFire_in: rIn.get('simFire_mean'),
    simFire_ring: rRing.get('simFire_mean'),
    n_in: rIn.get('simPre_count'),
    n_ring: rRing.get('simPre_count')
  });
};

// ---------- Quick test in the console on the 3 smallest fires ----------
print('Fires in this test (2019–2024):', forestFires.size());
print('Test on 3 small fires:', forestFires.sort('area_ha').limit(3).map(checkFire));

// ---------- Full run: export (Tasks tab -> Run) ----------
Export.table.toDrive({
  collection: forestFires.map(checkFire),
  description: 'step2_leakage_check',
  fileFormat: 'CSV'
});
