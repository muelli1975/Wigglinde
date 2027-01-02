# Repository guidance

Read `GUI_STANDARD.md` before GUI, labels, interaction, output-path,
or asset changes. The file is an unchanged reference from SplatTricia; its explicit
rules for other projects do not become Wigglinde features. Read `docs/PROJECT.md`
for this project's agreed scope and `docs/DEVELOPMENT.md` for its actual status.

- The user is Christoph. Product language is German, with English support.
- Build a restrained converter, with the established Stereo-Tools colors and
  SplatTricia interaction conventions. Do not invent controls or alter stereo
  mathematics or defaults without discussing meaningful changes.
- Quality and resolution must not be lowered automatically. Do not silently
  switch devices, replace an estimator, crop source images, or make model downloads.
- The application must run locally and offline after setup. Keep required models
  under `models`; report missing local files clearly. No accounts or telemetry.
- Preserve originals. Record transforms and inference settings in diagnostic output.
- Input pairs are already aligned. No automatic/manual alignment, source crop,
  or convergence/window change. Remove temporary matching offsets after inference.
- The converter assumes Full-SBS with normal-width views, like the other
  Stereo-Tools. No Half-SBS selector or format auto-detection was agreed.
- Input order is fixed: left view on the left, right view on the right. No L/R swap.
- Normal PCs remain a target. Measure CPU time and RAM; never hide resource limits
  by silently lowering resolution, quality, or model precision.
- Keep expensive geometry verification and full output-decode checks in explicit
  development tests, outside normal batch processing. Reuse model sessions and
  computed views; do not rerender repeated animation cycles or the return path.
- Use established stereo correspondence, visibility, and view-synthesis methods.
  Keep research diagnostics separate from product input validation. Do not add
  speculative checks that reject otherwise usable photographs.
- Code, model weights and runtime dependencies can have different licenses.
  Retain the exact notices applicable to each distributed component. Never copy
  the research-only FoundationStereo source into the application.
- User-authorized 1.0 rebuild (17 October 2026): fixed native Simple factor 5,
  no blending controls. Keep the experimental 1.1 blending options out of 1.0.
- Current milestone: version 1.0, LAS2-H (four iterations; CPU Float32, GPU mixed Float16/Float32), CPU/DirectML + RVS CPU.
  Precision 1, RGB, Simple 5, normalized encoded sRGB without extra gamma
  conversions. Default MP4 720p / CPU. Optional jointly normalized 16-bit depth maps.
  Output folders wiggle/depth_maps. Folder input processes direct images only,
  no subfolders or folder prefixes in filenames. Precision-1 memory estimates;
  existing temporary/final PNG compression retained. Persist language, device,
  last input paths, output mode/folder, depth option and animation settings,
  matching SplatTricia without automatically starting processing.
  Lenticular options remain postponed.
  A passing packaged smoke test does not establish full real-photo quality,
  Windows 10/11 desktop validation, or parity with SplatTricia.
- Changes stay in this repository. Do not edit other Stereo-Tools repositories
  as a side effect. A change to the shared standard requires explicit coordination.
- Test geometry and output behavior with meaningful examples. Do not create
  slow, arbitrary acceptance gates or claim unrun tests have passed.

## Authorized 1.1 Test 3 experiment (18 October 2026)

Christoph requests removing OpenGL and the iteration selector from the test build,
cleaning their code/dependencies/models, and comparing LAS2 variants.
Explicit S/M/L/H model menu, default H. H has four fixed iterations and its
existing CPU FP32 / DirectML mixed policy. S/M/L use the same explicit CPU FP32 /
DirectML mixed policy at Christoph's request. Numerical differences are recorded;
S exceeds the H small-shape comparison tolerance and is not claimed equivalent.
Unchanged CPU RVS Precision 1 Simple 5 and geometry/export behavior. No GL backend
or eight-iteration graphs in this package. Separately investigate IGEV++ quality,
code/weight licenses, CPU/ONNX/DirectML; do not bundle an unverified integration.

## Authorized 1.1 Test 4: IGEV++ Middlebury

Christoph requests integrating official Middlebury and assessing requirements.
Add it to the existing model menu, preserve H default
and LAS2 graphs. Fixed16 iterations and maxdisp768; CPU Float32, GPU mixed, CPU RVS.
No torch/timm/CUDA runtime dependency, no automatic download/fallback. Preserve
shared ONNX transport math and signed offsets. Verify native/operator/ONNX parity,
small widths, real-photo render, mixed graph, cancellation and actual Windows EXE.
Use official MIT project notice for the official linked checkpoint, recording
that this is the project-license reading and no separate weight statement exists.
Include provenance and relevant notices; do not invent a new permission gate.

## Authorized final 1.1 (18 October 2026)

Christoph requests finishing and releasing 1.1 after practical testing. Only
LAS2-H (default, 4 iterations) and IGEV++ Middlebury (16 iterations). No S/M/L,
ETH3D or Selective/RT variants in the package. Preserve CPU Float32 / Windows
DirectML mixed, CPU RVS P1/Simple5, geometry and all export settings. Fixed model
suffixes las2-h / igev-middlebury on animations, sequences and depth maps; include
model/iterations/precision/device in depth JSON. Preserve bilingual GUI layout.
User reports successful Middlebury 2160p processing on RTX 3060 12 GB; record as
one real-hardware success, not a universal memory guarantee. Finish the existing
four platform packages and release v1.1; do not overwrite historical v1.0.

## Agreed decisions and application startup

Treat Christoph's explicit decisions as requirements for implementation, test builds and releases. Preserve their intent when choosing tools or languages. Before editing, check the relevant agreements. Before building, check the actual diff, entry point and build command against them. If a concrete technical obstacle requires a departure, explain the conflict and obtain Christoph's agreement before implementing it.

Follow the existing Windows packaging workflow in `tools/package_windows.py`. Introducing an additional application starter, wrapper or bootstrap process requires Christoph's prior agreement in any language.

## Shared desktop conventions

1. Follow the target operating system's conventions for common tasks, keyboard shortcuts, focus, navigation and dialogs.
2. Before changing a control, inspect the equivalent feature in the other applications. Reuse the established implementation and interaction where they fit this project.
3. Review earlier fixes and regression tests for the same behavior. Adapt the relevant tests and add coverage for any newly fixed defect.
4. Keep equivalent controls consistent in wording, tooltips, spacing, colors and behavior. Check the rendered interface in each supported language at minimum and normal window sizes and at relevant display scaling settings. For selectors, verify that long names fit both in the menu and after selection.
5. Preserve agreed project-specific behavior. Before departing from a standard or shared behavior, explain the concrete benefit and tradeoffs to Christoph and obtain his agreement.

In UI text, documentation and release notes, call the images in a stereo pair "linkes Halbbild" and "rechtes Halbbild" in German and "left view" and "right view" in English.

## Branch policy

- Keep `main` at the current published version. Use one shared `development/<version>` branch for the next version and, only when needed, at most one `maintenance/<version>` branch per older version still being maintained.
- Before starting work, identify the existing branch for the intended version and verify its source state. Reuse it even if it has an older name. If the correct branch is unclear, ask Christoph before creating another one.
- Commit individual fixes, documentation and help changes on the appropriate version branch. Run tests, package checks and releases from that same branch or its exact commit. Do not create separate branches for these tasks.
- The nine completed experiments are archived in the verified Git backup of 24 December 2026. Do not recreate their branches for routine work.
- Before deleting a branch, check outstanding changes, pull requests and workflow references. Verify that unique commits are recoverable and obtain Christoph's explicit approval.

## Release notes

Compare each release with the previous public version, including maintenance updates. Describe what users can now do and which visible problems were fixed. For a first release, explain what the program does. Write the German section first and the English section second in the same file, docs/releases/<version>.md. Use this file for the public release description. Put implementation parameters and individual preset settings in the technical documentation unless Christoph explicitly asks to include them. Preserve essential installation instructions and verified download references.

Review each item in both languages before publishing or updating a release. Keep it only if it helps someone choose a package, decide whether to update, install or use the program, or understand a visible change. Describe the result in concrete terms. For example, say that interrupted model downloads can resume. Leave out descriptions of the downloader and its certificate checks.

Unless Christoph explicitly requests them, keep bundled script names, processing internals, CPU/GPU task allocation, logging, signing details, cosmetic changes and build or test reports in technical documentation. Keep practical requirements, limitations, necessary steps, required notices and warnings about changes to settings or possible data loss. Omit vague maintenance summaries and repeated explanations of the download table.

Keep download links and checksums together in the download section. Verify any package source link against the build records for the published files, including after package replacements. Correct outdated links and remove duplicate references. When editing the wording alone, leave release files, checksums and tags unchanged.

## Native package checks before release

Run the packaged application on every offered operating system and architecture. The first visible window must have its final geometry and controls. Use the existing release workflow to stage final archives, test them on native desktops and publish those same bytes only after every check succeeds. Apply this dependency to new release and package replacement workflows as well.

## Package contents

Apply section “Paketinhalt und Bereinigung” of the pinned shared standard to every test build, update and release. Run the package checks on staging and on the finished archive. Review each new dependency, model and path with its consumer. Keep development tools, comparisons and backups outside the delivery. Do not refresh the allowlist automatically, remove user data or infer permission to publish from passing tests.
