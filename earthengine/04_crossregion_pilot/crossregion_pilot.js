// =====================================================================
// STEP 4 — Cross-region pilot: 35 forest fires in 8 western ecoregions
// Same pipeline as the 5-fire pilot, with the fixes for the full run:
//   * AlphaEarth averaged from 10 m to the Landsat 30 m grid (mean of 9 pixels)
//   * terrain averaged to the same grid; everything sampled ON the Landsat grid
//   * forest-only mask (tree cover >= 10%, woodland/savanna types excluded)
//   * fire weather added: gridMET ERC, VPD and wind, 31 days from ignition
// Points are exported dense (1,500 per fire); they are thinned to >= 90 m
// apart afterwards in Python.
// Export: Tasks tab -> Run on 'step4_crossregion_samples'.
// =====================================================================

var FIRE_IDS = [
  // Sierra Nevada (the 5 original pilot fires + 3 new)
  'CA4005312066920190904', 'CA4027912076220200817', 'CA4042112086320200718',
  'CA3862811985720210704', 'CA3568711855020210818',
  'CA3782611887220190726', 'CA3627811855020210815', 'CA3781211964620200725',
  // Klamath Mountains
  'OR4292012329520190725', 'OR4290112311120210802', 'OR4246712268320200908',
  // Cascades
  'OR4316012207020200908', 'OR4332212268620210706', 'OR4488112199320210803', 'OR4290412284620210802',
  // Idaho Batholith
  'ID4526711506920210717', 'ID4498311499320210717', 'ID4583711495820210717', 'ID4553611580520210823',
  // Northern Rockies
  'MT4834011596820210707', 'WA4877811903420210803', 'ID4762711608320210708', 'MT4770211530620210707',
  // Middle Rockies
  'MT4473311160020210701', 'WY4494710777120210717', 'MT4609911223320200829', 'WY4437710988020190902',
  // Southern Rockies
  'CO3985110606520200814', 'NM3626410534020201018', 'CO4014310679820210620', 'CO4072710682420210709',
  // Arizona–New Mexico Mountains (transfer region)
  'AZ3634811228620190725', 'AZ3504411184020190902', 'AZ3502311152420190711', 'AZ3453311119120190712'
];
var POINTS_PER_FIRE = 1500;

var WOODLAND = [3016, 3017, 3019, 3025, 3049, 3059, 3115, 3116, 3119, 3202, 3203,
                3008, 3029, 3112, 3113, 3118, 3201, 3266, 3111, 3062, 3114, 3230];

// ---------- Fires ----------
var eco = ee.FeatureCollection('EPA/Ecoregions/2013/L3');
var fires = ee.FeatureCollection('USFS/GTAC/MTBS/burned_area_boundaries/v1')
  .filter(ee.Filter.inList('Event_ID', FIRE_IDS))
  .map(function (f) {
    var date = ee.String(f.get('Event_ID')).slice(-8);
    var e = eco.filterBounds(f.geometry().centroid(100));
    return f.set({
      year: ee.Number.parse(date.slice(0, 4)),
      ig_date: date,
      eco: ee.Algorithms.If(e.size().gt(0), ee.Feature(e.first()).get('us_l3name'), 'none')
    });
  });
print('Fires found (should be 35):', fires.size());

// ---------- Static layers ----------
var evc = ee.ImageCollection('LANDFIRE/Vegetation/EVC/v1_4_0').mosaic().select('EVC');
var evt = ee.ImageCollection('LANDFIRE/Vegetation/EVT/v1_4_0')
  .map(function (img) { return img.select('EVT').toInt(); }).mosaic();
var forest = evc.gte(101).and(evc.lte(109))
  .and(evt.remap(WOODLAND, ee.List.repeat(1, WOODLAND.length), 0).not());

var dem = ee.Image('USGS/3DEP/10m').select('elevation');
var terr = ee.Terrain.products(dem);
var aspRad = terr.select('aspect').multiply(Math.PI / 180);
var terrain = dem.rename('elev').addBands(terr.select('slope'))
  .addBands(aspRad.cos().rename('northness')).addBands(aspRad.sin().rename('eastness'))
  .setDefaultProjection(dem.projection());

var gridmet = ee.ImageCollection('IDAHO_EPSCOR/GRIDMET');
var emb = ee.ImageCollection('GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL');

// ---------- Landsat ----------
var prep = function (img) {
  var qa = img.select('QA_PIXEL');
  var clear = qa.bitwiseAnd(1 << 1).eq(0).and(qa.bitwiseAnd(1 << 3).eq(0))
    .and(qa.bitwiseAnd(1 << 4).eq(0)).and(qa.bitwiseAnd(1 << 5).eq(0));
  var sr = img.select(['SR_B4', 'SR_B5', 'SR_B6', 'SR_B7']).multiply(0.0000275).add(-0.2);
  return sr.normalizedDifference(['SR_B5', 'SR_B7']).rename('NBR')
    .addBands(sr.normalizedDifference(['SR_B5', 'SR_B4']).rename('NDVI'))
    .addBands(sr.normalizedDifference(['SR_B5', 'SR_B6']).rename('NDMI'))
    .updateMask(clear);
};
var landsat = ee.ImageCollection('LANDSAT/LC08/C02/T1_L2')
  .merge(ee.ImageCollection('LANDSAT/LC09/C02/T1_L2'));
var composite = function (geom, y) {
  y = ee.Number(y);
  return landsat.filterBounds(geom)
    .filterDate(ee.Date.fromYMD(y, 6, 1), ee.Date.fromYMD(y, 10, 1)).map(prep).mean();
};

// ---------- Per fire ----------
var sampleFire = function (f) {
  var y = ee.Number(f.get('year'));
  var g = f.geometry();
  var lsProj = ee.Image(landsat.filterBounds(g).first()).select('SR_B4').projection();

  // Severity (RBR) on the Landsat grid
  var pre = composite(g, y.subtract(1));
  var post = composite(g, y.add(1));
  var dnbrRaw = pre.select('NBR').subtract(post.select('NBR')).multiply(1000);
  var ring = g.buffer(180, 30).difference(g, 30);
  var offset = ee.Number(dnbrRaw.reduceRegion({
    reducer: ee.Reducer.mean(), geometry: ring, scale: 30, crs: lsProj, maxPixels: 1e9, tileScale: 4
  }).get('NBR'));
  var dnbr = dnbrRaw.subtract(offset).rename('dNBR');
  var rbr = dnbr.divide(pre.select('NBR').add(1.001)).rename('RBR');

  // AlphaEarth, year before ignition: mean of the 10 m pixels in each 30 m Landsat cell
  var embTiles = emb.filterBounds(g)
    .filterDate(ee.Date.fromYMD(y.subtract(1), 1, 1), ee.Date.fromYMD(y, 1, 1));
  var emb30 = embTiles.mosaic()
    .setDefaultProjection(ee.Image(embTiles.first()).projection())
    .reduceResolution({reducer: ee.Reducer.mean(), maxPixels: 64})
    .reproject(lsProj);

  var terr30 = terrain.reduceResolution({reducer: ee.Reducer.mean(), maxPixels: 64})
    .reproject(lsProj);

  // Fire weather: mean of the 31 days from ignition (one value per fire)
  var ig = ee.Date.parse('yyyyMMdd', f.get('ig_date'));
  var wx = gridmet.filterDate(ig, ig.advance(31, 'day')).select(['erc', 'vpd', 'vs']).mean()
    .reduceRegion({reducer: ee.Reducer.mean(), geometry: g.centroid(100).buffer(5000),
                   scale: 4000, maxPixels: 1e8});

  var stack = rbr.addBands(dnbr)
    .addBands(pre.select(['NBR', 'NDVI', 'NDMI'], ['NBR_pre', 'NDVI_pre', 'NDMI_pre']))
    .addBands(terr30).addBands(emb30)
    .updateMask(forest.reproject(lsProj));

  var pts = stack.sample({
    region: g.buffer(-100, 30), projection: lsProj, scale: 30,
    numPixels: POINTS_PER_FIRE, seed: 42, geometries: true, tileScale: 8
  });
  return pts.map(function (p) {
    var c = p.geometry().transform('EPSG:4326', 1).coordinates();
    return p.set({
      fire: f.get('Incid_Name'), Event_ID: f.get('Event_ID'), eco: f.get('eco'),
      year: y, lon: c.get(0), lat: c.get(1),
      erc: wx.get('erc'), vpd: wx.get('vpd'), vs: wx.get('vs'), dnbr_offset: offset
    });
  });
};

var samples = fires.map(sampleFire).flatten();

// Quick check on one fire before exporting
print('Example points (one fire):', sampleFire(ee.Feature(fires.first())).limit(3));

Export.table.toDrive({
  collection: samples,
  description: 'step4_crossregion_samples',
  fileFormat: 'CSV'
});
