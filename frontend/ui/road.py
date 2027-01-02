"""The road band of the home page: one slice per 100 m segment."""
from core.colors import COLORS

STYLE = """
<style>
.road { background:#33363b; border-radius:6px; padding:8px 0; margin:4px 0 6px; }
.road-lane { position:relative; display:flex; height:46px;
             border-top:3px solid #f4f4f4; border-bottom:3px solid #f4f4f4; }
.road-lane i { flex:1 1 0; min-width:0; }
.road-axis { position:absolute; left:0; right:0; top:50%; height:3px; margin-top:-1.5px;
             background:repeating-linear-gradient(90deg,#f4f4f4 0 28px,transparent 28px 52px); }
.road-legend { display:flex; flex-wrap:wrap; gap:4px 18px; font-size:.85rem; opacity:.85; }
.road-legend b { display:inline-block; width:10px; height:10px; margin-right:6px;
                 outline:1px solid #8a8f98; }
[data-testid="stFileUploaderDropzone"] { min-height:150px; border:2px dashed #8a8f98; }
</style>
"""


def road_html(stars=None):
    """Empty asphalt before the import, then the share of each rating, worst first."""
    slices = "".join(f'<i style="background:{COLORS[s][0]}"></i>' for s in sorted(stars or []))
    html = f'{STYLE}<div class="road"><div class="road-lane">{slices}<span class="road-axis"></span></div></div>'
    if stars:
        html += '<div class="road-legend">' + "".join(
            f'<span><b style="background:{COLORS[n][0]}"></b>{n} étoile{"s" if n > 1 else ""}</span>'
            for n in sorted(COLORS)) + "</div>"
    return html