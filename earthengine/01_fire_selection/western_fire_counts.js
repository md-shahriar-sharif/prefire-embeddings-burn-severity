// =====================================================================
// STEP 1b — How many forest fires could each western state add?
// MTBS wildfires 2018–2024 in 11 western states, with forest share,
// state and EPA Level III ecoregion for each fire.
// Console: quick counts of ALL wildfires per state (no forest filter).
// Export (Tasks tab -> Run): one row per fire, for the full table.
// =====================================================================

var START_YEAR = 2018;
var END_YEAR = 2024;
var WEST = ['WA', 'OR', 'CA', 'ID', 'MT', 'WY', 'NV', 'UT', 'CO', 'AZ', 'NM'];

var mtbs = ee.FeatureCollection('USFS/GTAC/MTBS/burned_area_boundaries/v1');
var eco = ee.FeatureCollection('EPA/Ecoregions/2013/L3');

// State = first two letters of the MTBS Event_ID; ignition date = last 8 characters
var addInfo = function (f) {
  var id = ee.String(f.get('Event_ID'));
  var date = id.slice(-8);
  return f.set({
    st: id.slice(0, 2),
    year: ee.Number.parse(date.slice(0, 4)),
    month: ee.Number.parse(date.slice(4, 6)),
    area_ha: ee.Number(f.get('BurnBndAc')).multiply(0.404686)
  });
};

var fires = mtbs
  .filter(ee.Filter.inList('Incid_Type', ['Wildfire', 'Wildland Fire Use']))
  .map(addInfo)
  .filter(ee.Filter.inList('st', WEST))
  .filter(ee.Filter.rangeContains('year', START_YEAR, END_YEAR));

// ---------- Quick console counts (cheap: no forest calculation) ----------
print('All MTBS wildfires 2018–2024, by state:', fires.aggregate_histogram('st'));
print('All MTBS wildfires, by year:', fires.aggregate_histogram('year'));

// ---------- Ecoregion of each fire (by centre point) ----------
fires = fires.map(function (f) {
  var e = eco.filterBounds(f.geometry().centroid(100));
  return f.set({
    eco: ee.Algorithms.If(e.size().gt(0), ee.Feature(e.first()).get('us_l3name'), 'none'),
    eco_code: ee.Algorithms.If(e.size().gt(0), ee.Feature(e.first()).get('us_l3code'), 'none')
  });
});

// ---------- Forest share (same LANDFIRE mask as step 1) ----------
var evc = ee.ImageCollection('LANDFIRE/Vegetation/EVC/v1_4_0').mosaic().select('EVC');
var forest = evc.gte(101).and(evc.lte(109));

fires = forest.rename('forest_frac').reduceRegions({
  collection: fires,
  reducer: ee.Reducer.mean().setOutputs(['forest_frac']),
  scale: 90,
  tileScale: 4
});

// ---------- Export (Tasks tab -> Run) ----------
Export.table.toDrive({
  collection: fires.select(
    ['Event_ID', 'Incid_Name', 'st', 'eco', 'eco_code', 'year', 'month', 'area_ha', 'forest_frac'],
    null, false),
  description: 'western_fire_counts',
  fileFormat: 'CSV'
});
