---
tags:
  - 2brain
  - 2brain/arch
  - project/knowledge-hub
type: architecture
component: Map_Visualization_Generation
---

```mermaid
graph LR
    Map_Graph_Construction_Floorplan_Integration["Map Graph Construction & Floorplan Integration"]
    Markdown_Block_Inline_Rendering_Engine["Markdown Block & Inline Rendering Engine"]
    Browser_Page_Assembly_Start_Page["Browser Page Assembly & Start Page"]
    Map_Graph_Construction_Floorplan_Integration -- "Pipeline completion trigger: map stage refreshes browser pages after Floorplan build" --> Browser_Page_Assembly_Start_Page
    Markdown_Block_Inline_Rendering_Engine -- "Asset constant injection: rendering engine embeds Mermaid loader coordinates into every generated HTML page" --> Map_Graph_Construction_Floorplan_Integration
    Browser_Page_Assembly_Start_Page -- "Per-page rendering delegation: assembly layer dispatches each Markdown source to the pure text-to-HTML engine" --> Markdown_Block_Inline_Rendering_Engine
```

## Details

The map-stage generator that builds the module graph map, prunes test trees, resolves kept modules and their nearest ancestors, and renders the result as Mermaid assets and an HTML view.

### Map Graph Construction & Floorplan Integration
The core map-building pipeline: dispatches the map command, executes the pinned Floorplan scripts to produce the interactive module tree, constructs the architecture.json document (pruning test trees, resolving kept modules and their nearest ancestors, extracting de-duplicated call edges), and provisions the pinned Mermaid JS asset for offline diagram rendering. This is the data half of the map stage — everything that shapes what gets drawn.

**Related Classes/Methods**:

- `scripts.repo.graph_map.to_architecture`:144-166
- `scripts.repo.graph_map._kept_modules`:105-107
- `scripts.repo.graph_map._file_edges`:130-141
- `scripts.repo.floorplan.run_script`:92-108
- `scripts.repo.mermaid_asset.install_mermaid`:78-82

**Source Files:**

- `scripts/repo.py`
  - `scripts.repo._cmd_map` (L186-L188) - Function
- `scripts/repo/commands.py`
  - `scripts.repo.commands._run_map_step` (L228-L238) - Function
- `scripts/repo/floorplan.py`
  - `scripts.repo.floorplan._checkout_is_pinned` (L46-L52) - Function
  - `scripts.repo.floorplan.checkout_dir` (L74-L76) - Function
  - `scripts.repo.floorplan.pinned_scripts` (L79-L89) - Function
  - `scripts.repo.floorplan.run_script` (L92-L108) - Function
- `scripts/repo/graph_map.py`
  - `scripts.repo.graph_map.first_sentence` (L59-L66) - Function
  - `scripts.repo.graph_map._is_test_tree` (L69-L71) - Function
  - `scripts.repo.graph_map._nearest_kept_ancestor` (L74-L81) - Function
  - `scripts.repo.graph_map._node_ids` (L84-L102) - Function
  - `scripts.repo.graph_map._kept_modules` (L105-L107) - Function
  - `scripts.repo.graph_map._node` (L110-L127) - Function
  - `scripts.repo.graph_map._file_edges` (L130-L141) - Function
  - `scripts.repo.graph_map.to_architecture` (L144-L166) - Function
  - `scripts.repo.graph_map.to_descriptions` (L169-L181) - Function
  - `scripts.repo.graph_map.with_repo_name` (L184-L202) - Function
- `scripts/repo/map_command.py`
  - `scripts.repo.map_command._write_json` (L46-L49) - Function
  - `scripts.repo.map_command._code_files` (L52-L55) - Function
  - `scripts.repo.map_command._file_purposes` (L70-L72) - Function
  - `scripts.repo.map_command._real_repo_name` (L75-L77) - Function
  - `scripts.repo.map_command._rename_scan_repo` (L80-L83) - Function
  - `scripts.repo.map_command._host_url` (L94-L98) - Function
  - `scripts.repo.map_command._install_mermaid_or_warn` (L101-L108) - Function
  - `scripts.repo.map_command.run_map` (L111-L148) - Function
- `scripts/repo/mermaid_asset.py`
  - `scripts.repo.mermaid_asset._sri` (L40-L42) - Function
  - `scripts.repo.mermaid_asset.cached_path` (L45-L47) - Function
  - `scripts.repo.mermaid_asset._verified` (L50-L55) - Function
  - `scripts.repo.mermaid_asset.fetch_mermaid` (L58-L75) - Function
  - `scripts.repo.mermaid_asset.install_mermaid` (L78-L82) - Function
- `scripts/repo/modules.py`
  - `scripts.repo.modules._parent` (L149-L150) - Function
  - `scripts.repo.modules._directory_of` (L153-L166) - Function
  - `scripts.repo.modules._is_test_tree` (L169-L171) - Function
  - `scripts.repo.modules._subtree_index` (L174-L187) - Function
  - `scripts.repo.modules._split_into_modules` (L190-L206) - Function
  - `scripts.repo.modules._split_into_modules.visit` (L195-L203) - Function
  - `scripts.repo.modules._next_merge` (L209-L231) - Function
  - `scripts.repo.modules._merge_to_limit` (L234-L252) - Function
  - `scripts.repo.modules.select_modules` (L255-L274) - Function
  - `scripts.repo.modules._assign` (L277-L285) - Function

### Markdown Block & Inline Rendering Engine
The low-level Markdown-to-HTML conversion engine. Dispatches each line into a block type (heading, fenced code, table, list, blockquote, paragraph), renders inline markup (code spans, bold, italic, Markdown links, Obsidian wikilinks), and resolves cross-page relative links so that .md targets become .html URLs within the browser-copy tree. This is the syntax half — it knows how to turn text into HTML but not which pages to render.

**Related Classes/Methods**:

- `scripts.repo.html_view._block`:198-227
- `scripts.repo.html_view._inline`:97-112
- `scripts.repo.html_view._resolve`:84-88
- `scripts.repo.html_view._table`:131-144
- `scripts.repo.html_view._list`:147-162

**Source Files:**

- `scripts/repo/html_view.py`
  - `scripts.repo.html_view.view_path` (L78-L81) - Function
  - `scripts.repo.html_view._resolve` (L84-L88) - Function
  - `scripts.repo.html_view._href` (L91-L94) - Function
  - `scripts.repo.html_view._inline` (L97-L112) - Function
  - `scripts.repo.html_view._inline.keep_code` (L101-L104) - Function
  - `scripts.repo.html_view._wikilink` (L115-L119) - Function
  - `scripts.repo.html_view._link` (L122-L128) - Function
  - `scripts.repo.html_view._table` (L131-L144) - Function
  - `scripts.repo.html_view._table.cells` (L134-L136) - Function
  - `scripts.repo.html_view._table.row` (L138-L141) - Function
  - `scripts.repo.html_view._list` (L147-L162) - Function
  - `scripts.repo.html_view._fence` (L165-L170) - Function
  - `scripts.repo.html_view._collect` (L173-L178) - Function
  - `scripts.repo.html_view._is_plain` (L181-L185) - Function
  - `scripts.repo.html_view._block` (L198-L227) - Function
- `scripts/repo/start_page.py`
  - `scripts.repo.start_page._view` (L59-L61) - Function

### Browser Page Assembly & Start Page
The high-level page lifecycle and output orchestration. Discovers which Markdown sources deserve a browser copy, renders each into a full HTML document (with the Mermaid loader script and back-navigation), writes the files to the view directory, prunes stale copies, and generates the 2BRAIN.html start page that lists all available shortcuts. This is the delivery half — it decides which pages exist, where they land, and how the user navigates between them.

**Related Classes/Methods**:

- `scripts.repo.html_view.write_views`:267-282
- `scripts.repo.html_view.render_page`:245-259
- `scripts.repo.html_view.source_pages`:69-75
- `scripts.repo.start_page.refresh_browser_files`:113-118
- `scripts.repo.start_page.Shortcut`:30-35

**Source Files:**

- `scripts/repo/html_view.py`
  - `scripts.repo.html_view.source_pages` (L69-L75) - Function
  - `scripts.repo.html_view.render_markdown` (L188-L195) - Function
  - `scripts.repo.html_view._local_src` (L240-L242) - Function
  - `scripts.repo.html_view.render_page` (L245-L259) - Function
  - `scripts.repo.html_view._title` (L262-L264) - Function
  - `scripts.repo.html_view.write_views` (L267-L282) - Function
  - `scripts.repo.html_view._prune` (L285-L289) - Function
- `scripts/repo/start_page.py`
  - `scripts.repo.start_page.Shortcut` (L30-L35) - Class
  - `scripts.repo.start_page._candidates` (L64-L77) - Function
  - `scripts.repo.start_page.existing_shortcuts` (L80-L82) - Function
  - `scripts.repo.start_page._item` (L85-L91) - Function
  - `scripts.repo.start_page.render_start_page` (L94-L110) - Function
  - `scripts.repo.start_page.refresh_browser_files` (L113-L118) - Function
  - `scripts.repo.start_page.write_start_page` (L121-L126) - Function
