// =====================================================================
// STEP 1c — Forest-only fire counts, 11 western states, 2018–2024
// Three definitions of "forest", computed for every MTBS wildfire:
//   forest_frac  = LANDFIRE tree cover >= 10%                (old, loose)
//   strict_frac  = tree cover >= 10% AND vegetation type is not a
//                  woodland/savanna (pinyon–juniper, juniper, oak
//                  woodland, mesquite, mountain mahogany, foothill pine)
//   closed_frac  = strict_frac AND tree cover >= 40%
// Ponderosa pine is kept as forest in all definitions.
// Export (Tasks tab -> Run): one row per fire.
// =====================================================================

var START_YEAR = 2018;
var END_YEAR = 2024;
var WEST = ['WA', 'OR', 'CA', 'ID', 'MT', 'WY', 'NV', 'UT', 'CO', 'AZ', 'NM'];

// LANDFIRE EVT codes treated as woodland or savanna (NOT forest)
var WOODLAND = [
  3016, 3017, 3019, 3025, 3049, 3059,       // pinyon–juniper and juniper woodlands
  3115, 3116, 3119, 3202, 3203,             // juniper savannas / western juniper
  3008, 3029, 3112, 3113, 3118, 3201, 3266, // oak woodlands and savannas
  3111,                                     // mesquite woodland
  3062,                                     // curl-leaf mountain mahogany woodland
  3114, 3230                                // foothill (gray) pine woodland
];

var mtbs = ee.FeatureCollection('USFS/GTAC/MTBS/burned_area_boundaries/v1');
var eco = ee.FeatureCollection('EPA/Ecoregions/2013/L3');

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

fires = fires.map(function (f) {
  var e = eco.filterBounds(f.geometry().centroid(100));
  return f.set({
    eco: ee.Algorithms.If(e.size().gt(0), ee.Feature(e.first()).get('us_l3name'), 'none'),
    eco_code: ee.Algorithms.If(e.size().gt(0), ee.Feature(e.first()).get('us_l3code'), 'none')
  });
});

// ---------- Forest masks ----------
var evc = ee.ImageCollection('LANDFIRE/Vegetation/EVC/v1_4_0').mosaic().select('EVC');
// EVT tiles (CONUS, AK, HI) have different data types, so mosaic() fails:
// cast every tile to the same integer type first
var evt = ee.ImageCollection('LANDFIRE/Vegetation/EVT/v1_4_0')
  .map(function (img) { return img.select('EVT').toInt(); })
  .mosaic();

var tree10 = evc.gte(101).and(evc.lte(109));            // tree cover >= 10%
var tree40 = evc.gte(104).and(evc.lte(109));            // tree cover >= 40%
var woodland = evt.remap(WOODLAND, ee.List.repeat(1, WOODLAND.length), 0);
var strict = tree10.and(woodland.not());
var closed = tree40.and(woodland.not());

var masks = tree10.rename('forest_frac')
  .addBands(strict.rename('strict_frac'))
  .addBands(closed.rename('closed_frac'))
  .unmask(0);

fires = masks.reduceRegions({
  collection: fires,
  reducer: ee.Reducer.mean(),
  scale: 90,
  tileScale: 4
});

// Quick sanity check on a few fires
print('Example fires:', fires.limit(5));

Export.table.toDrive({
  collection: fires.select(
    ['Event_ID', 'Incid_Name', 'st', 'eco', 'eco_code', 'year', 'month', 'area_ha',
     'forest_frac', 'strict_frac', 'closed_frac'],
    null, false),
  description: 'western_forest_only',
  fileFormat: 'CSV'
});
