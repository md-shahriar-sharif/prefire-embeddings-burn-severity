// =====================================================================
// STEP 3 — Pilot pipeline on 5 California forest fires
// Severity (RBR, Parks et al. method) + predictors (pre-fire indices,
// terrain, AlphaEarth embedding from the year before ignition)
// Output: one CSV of sample points -> models are run outside Earth Engine.
// =====================================================================

// Five mid-sized Sierra Nevada / southern Sierra forest fires, 2019–2021
var FIRE_IDS = [
  'CA4005312066920190904',   // WALKER   2019, ~23,800 ha
  'CA4027912076220200817',   // SHEEP    2020, ~11,800 ha
  'CA4042112086320200718',   // HOG      2020,  ~3,900 ha
  'CA3862811985720210704',   // TAMARACK 2021, ~28,400 ha
  'CA3568711855020210818'    // FRENCH   2021, ~11,100 ha
];
var POINTS_PER_FIRE = 2000;

// ---------- Fires ----------
var addInfo = function (f) {
  var date = ee.String(f.get('Event_ID')).slice(-8);
  return f.set('year', ee.Number.parse(date.slice(0, 4)));
};
var fires = ee.FeatureCollection('USFS/GTAC/MTBS/burned_area_boundaries/v1')
  .filter(ee.Filter.inList('Event_ID', FIRE_IDS))
  .map(addInfo);
print('Pilot fires:', fires.aggregate_array('Incid_Name'), fires.aggregate_array('year'));

// ---------- Forest mask (same as steps 1–2) ----------
var evc = ee.ImageCollection('LANDFIRE/Vegetation/EVC/v1_4_0').mosaic().select('EVC');
var forest = evc.gte(101).and(evc.lte(109));

// ---------- Terrain ----------
var dem = ee.Image('USGS/3DEP/10m').select('elevation');
// Fallback if 3DEP errors: var dem = ee.Image('NASA/NASADEM_HGT/001').select('elevation');
var terr = ee.Terrain.products(dem);
var aspRad = terr.select('aspect').multiply(Math.PI / 180);
var terrain = dem.rename('elev')
  .addBands(terr.select('slope'))
  .addBands(aspRad.cos().rename('northness'))
  .addBands(aspRad.sin().rename('eastness'));

// ---------- Landsat 8/9 surface reflectance ----------
var prep = function (img) {
  var qa = img.select('QA_PIXEL');
  var clear = qa.bitwiseAnd(1 << 1).eq(0)        // dilated cloud
    .and(qa.bitwiseAnd(1 << 3).eq(0))            // cloud
    .and(qa.bitwiseAnd(1 << 4).eq(0))            // cloud shadow
    .and(qa.bitwiseAnd(1 << 5).eq(0));           // snow
  var sr = img.select(['SR_B4', 'SR_B5', 'SR_B6', 'SR_B7']).multiply(0.0000275).add(-0.2);
  return sr.normalizedDifference(['SR_B5', 'SR_B7']).rename('NBR')
    .addBands(sr.normalizedDifference(['SR_B5', 'SR_B4']).rename('NDVI'))
    .addBands(sr.normalizedDifference(['SR_B5', 'SR_B6']).rename('NDMI'))
    .updateMask(clear);
};
var landsat = ee.ImageCollection('LANDSAT/LC08/C02/T1_L2')
  .merge(ee.ImageCollection('LANDSAT/LC09/C02/T1_L2'));

// Parks et al. (2018) style: mean composite over a summer window (Jun 1 – Sep 30)
var composite = function (geom, y) {
  y = ee.Number(y);
  return landsat.filterBounds(geom)
    .filterDate(ee.Date.fromYMD(y, 6, 1), ee.Date.fromYMD(y, 10, 1))
    .map(prep).mean();
};

// ---------- AlphaEarth ----------
var emb = ee.ImageCollection('GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL');
var embYear = function (y) {
  y = ee.Number(y);
  return emb.filterDate(ee.Date.fromYMD(y, 1, 1), ee.Date.fromYMD(y.add(1), 1, 1)).mosaic();
};

// ---------- Severity + predictor stack for one fire ----------
var buildStack = function (f) {
  var y = ee.Number(f.get('year'));
  var g = f.geometry();
  var pre = composite(g, y.subtract(1));     // summer before the fire
  var post = composite(g, y.add(1));         // summer after the fire

  var dnbrRaw = pre.select('NBR').subtract(post.select('NBR')).multiply(1000);
  // Offset = mean dNBR in an unburned 180 m ring outside the perimeter
  var ring = g.buffer(180, 30).difference(g, 30);
  var offset = ee.Number(dnbrRaw.reduceRegion({
    reducer: ee.Reducer.mean(), geometry: ring, scale: 30, maxPixels: 1e9, tileScale: 4
  }).get('NBR'));
  var dnbr = dnbrRaw.subtract(offset).rename('dNBR');
  var rbr = dnbr.divide(pre.select('NBR').add(1.001)).rename('RBR');

  return rbr.addBands(dnbr)
    .addBands(pre.select(['NBR', 'NDVI', 'NDMI'], ['NBR_pre', 'NDVI_pre', 'NDMI_pre']))
    .addBands(terrain)
    .addBands(embYear(y.subtract(1)))       // embedding from the year BEFORE ignition
    .updateMask(forest)
    .set('dnbr_offset', offset);
};

// ---------- Sample points ----------
var sampleFire = function (f) {
  var pts = buildStack(f).sample({
    region: f.geometry().buffer(-100, 30),   // stay off perimeter edges
    scale: 30,
    numPixels: POINTS_PER_FIRE,
    seed: 42,
    geometries: true,
    tileScale: 4
  });
  return pts.map(function (p) {
    var c = p.geometry().coordinates();
    return p.set({
      fire: f.get('Incid_Name'),
      Event_ID: f.get('Event_ID'),
      year: f.get('year'),
      lon: c.get(0),
      lat: c.get(1)
    });
  });
};

var samples = fires.map(sampleFire).flatten();

// ---------- Quick visual check: RBR for the Walker fire ----------
var walker = ee.Feature(fires.filter(ee.Filter.eq('Event_ID', FIRE_IDS[0])).first());
var walkerStack = buildStack(walker);
print('Walker dNBR offset (should be small, roughly -50 to +50):', walkerStack.get('dnbr_offset'));
Map.centerObject(walker, 11);
Map.addLayer(walkerStack.select('RBR').clip(walker.geometry()),
  {min: 0, max: 400, palette: ['1a9850', 'fee08b', 'f46d43', 'a50026']}, 'Walker RBR (green low → red high)');
Map.addLayer(ee.Image().byte().paint(fires, 1, 2), {palette: ['000000']}, 'Pilot fire perimeters');

// ---------- Export (Tasks tab -> Run) ----------
Export.table.toDrive({
  collection: samples,
  description: 'step3_pilot_5fires_samples',
  fileFormat: 'CSV'
});
