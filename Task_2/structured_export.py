import FreeCAD as App, Part, Import
from pathlib import Path
root=Path(__file__).parent
source=App.openDocument(str(root/'Aileron_Assembly.FCStd'))
doc=App.newDocument('ARK_Task2_Structured_Assembly')
assembly=doc.addObject('App::Part','Assembly');assembly.Label='ARK aileron assembly'
for o in source.Objects:
 group=doc.addObject('App::Part',o.Name+'_component');group.Label=o.Name
 feature=doc.addObject('Part::Feature',o.Name+'_solid');feature.Label=o.Name;feature.Shape=o.Shape.copy();group.addObject(feature);assembly.addObject(group)
doc.recompute();doc.saveAs(str(root/'Structured_Aileron_Assembly.FCStd'))
Import.export([assembly],str(root/'Structured_Aileron_Assembly.step'))
print('STRUCTURED ASSEMBLY exported',len(assembly.Group))
