from fontTools.ttLib import TTFont; from fontTools.varLib.instancer import instantiateVariableFont; import glob
f=[x for x in glob.glob('../node_modules/@fontsource-variable/archivo/files/*latin-wdth-normal.woff2') if 'ext' not in x][0]
t=TTFont(f); print(f,[ (a.axisTag,a.minValue,a.maxValue) for a in t['fvar'].axes]); t=instantiateVariableFont(t,{'wght':900,'wdth':125}); t.flavor=None; t.save('archivo.ttf')
