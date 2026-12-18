// =====================================================================
// STEP 1 — Fire inventory: California + Arizona–New Mexico Mountains
// Forested MTBS wildfires, 2018–2024
// Paste into https://code.earthengine.google.com and click Run.
// =====================================================================

var START_YEAR = 2018;
var END_YEAR = 2024;
var MIN_FOREST_FRAC = 0.5;   // keep fires that are at least 50% forest

// ---------- 1. Study regions ----------
var ca = ee.FeatureCollection('TIGER/2018/States')
  .filter(ee.Filter.eq('NAME', 'California'));
// EPA Level III ecoregion 23 = Arizona/New Mexico Mountains
var aznm = ee.FeatureCollection('EPA/Ecoregions/2013/L3')
  .filter(ee.Filter.inList('us_l3code', ['23', 23]));

var caGeom = ca.geometry();
var aznmGeom = aznm.geometry();
var studyGeom = caGeom.union(aznmGeom, 1000);

// ---------- 2. MTBS perimeters ----------
var mtbs = ee.FeatureCollection('USFS/GTAC/MTBS/burned_area_boundaries/v1');

// Sanity check: exact incident-type labels in the dataset
print('MTBS incident types (all years):', mtbs.aggregate_histogram('Incid_Type'));

// Ignition date is encoded in the last 8 characters of Event_ID (YYYYMMDD)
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

// Wildfires + wildland fire use (unplanned ignitions); prescribed fires excluded
var fires = mtbs
  .filterBounds(studyGeom)
  .filter(ee.Filter.inList('Incid_Type', ['Wildfire', 'Wildland Fire Use']))
  .map(addInfo)
  .filter(ee.Filter.rangeContains('year', START_YEAR, END_YEAR));

// Assign region by fire centroid
fires = fires.map(function (f) {
  var c = f.geometry().centroid(100);
  var region = ee.Algorithms.If(
    caGeom.contains(c, 100), 'CA',
    ee.Algorithms.If(aznmGeom.contains(c, 100), 'AZNM', 'other'));
  return f.set('region', region);
}).filter(ee.Filter.neq('region', 'other'));

// ---------- 3. Forest fraction (pre-fire LANDFIRE, ~2014 conditions) ----------
var evc = ee.ImageCollection('LANDFIRE/Vegetation/EVC/v1_4_0').mosaic().select('EVC');
var forest = evc.gte(101).and(evc.lte(109));   // EVC 101–109 = tree cover classes

// Fallback if the LANDFIRE asset errors: NLCD 2016 forest classes (41, 42, 43)
// var nlcd = ee.ImageCollection('USGS/NLCD_RELEASES/2016_REL')
//   .filter(ee.Filter.eq('system:index', '2016')).first().select('landcover');
// var forest = nlcd.eq(41).or(nlcd.eq(42)).or(nlcd.eq(43));

fires = forest.rename('forest_frac').reduceRegions({
  collection: fires,
  reducer: ee.Reducer.mean().setOutputs(['forest_frac']),
  scale: 90,          // coarse scale is fine for a screening fraction
  tileScale: 4
});

var forestFires = fires.filter(ee.Filter.gte('forest_frac', MIN_FOREST_FRAC));

// ---------- 4. Counts by year (light version, avoids memory limit) ----------
// A year that doesn't appear in a list had zero fires.
print('Forest fires, California:', forestFires.filter(ee.Filter.eq('region', 'CA')).size());
print('Forest fires, AZ–NM:', forestFires.filter(ee.Filter.eq('region', 'AZNM')).size());

print('CA forest fires by year:',
  forestFires.filter(ee.Filter.eq('region', 'CA')).aggregate_histogram('year'));
print('AZ–NM forest fires by year:',
  forestFires.filter(ee.Filter.eq('region', 'AZNM')).aggregate_histogram('year'));

// MTBS lag check: ALL California wildfires per year (no forest filter, so it's cheap)
var caAllByYear = mtbs
  .filterBounds(caGeom)
  .filter(ee.Filter.inList('Incid_Type', ['Wildfire', 'Wildland Fire Use']))
  .map(addInfo)
  .filter(ee.Filter.rangeContains('year', START_YEAR, END_YEAR))
  .aggregate_histogram('year');
print('CA ALL MTBS wildfires by year (lag check):', caAllByYear);

// ---------- 5. Map ----------
Map.setCenter(-114.5, 36.0, 5);
Map.addLayer(ca.style({color: '555555', fillColor: '00000000'}), {}, 'California');
Map.addLayer(aznm.style({color: '555555', fillColor: '00000000'}), {}, 'AZ–NM Mountains');
var paint = function (fc, color) {
  return ee.Image().byte().paint(fc, 1).visualize({palette: [color], opacity: 0.8});
};
Map.addLayer(paint(fires, 'bbbbbb'), {}, 'All fires (non-forest in grey)');
Map.addLayer(paint(forestFires.filter(ee.Filter.eq('region', 'CA')), 'd7301f'), {}, 'CA forest fires (train/test)');
Map.addLayer(paint(forestFires.filter(ee.Filter.eq('region', 'AZNM')), '2b8cbe'), {}, 'AZ–NM forest fires (transfer)');

// ---------- 6. Exports (Tasks tab → Run). No time limit, unlike the console ----------
var cols = ['Event_ID', 'Incid_Name', 'Incid_Type', 'region', 'ig_date', 'year',
            'month', 'doy', 'area_ha', 'forest_frac'];
Export.table.toDrive({
  collection: forestFires.select(cols, null, false),
  description: 'fire_inventory_forest_2018_2024',
  fileFormat: 'CSV'
});
Export.table.toDrive({
  collection: forestFires,
  description: 'fire_perimeters_forest_2018_2024',
  fileFormat: 'GeoJSON'   // SHP fails: some perimeters contain stray line pieces
});
