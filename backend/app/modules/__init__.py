"""Pattern-type modules. Each module owns its own data model, calculators,
validators and export profiles. Modules never import each other, so cross
stitch logic cannot leak into crochet logic (and the other way around)."""
