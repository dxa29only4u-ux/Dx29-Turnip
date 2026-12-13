# Driver variants

The first variant should be a conservative Android/AdrenoTools build using upstream-supported Adreno targets.

GPU-specific or experimental variants must be introduced only when a patch is required and has test evidence. Do not advertise an all-GPU package until each included GPU family is validated.

Each variant record should state:
- supported GPU IDs/generations;
- Mesa commit;
- patch set;
- Android ABI;
- package type;
- test status and known limitations.
