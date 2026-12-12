import json
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import pandapower.plotting as plot


def _get_bus_xy(net, idx):
    """Récupère les coordonnées (x, y) d'un bus (compatible pandapower 2.x et 3.x)."""
    if hasattr(net, "bus_geodata") and not net.bus_geodata.empty and idx in net.bus_geodata.index:
        return net.bus_geodata.loc[idx, "x"], net.bus_geodata.loc[idx, "y"]
    if "geo" in net.bus.columns and net.bus.loc[idx, "geo"] is not None:
        geo = net.bus.loc[idx, "geo"]
        if isinstance(geo, str):
            geo = json.loads(geo)
        return geo["coordinates"][0], geo["coordinates"][1]
    return 0.0, 0.0


def afficher_reseau_local(net, titre="Topologie et résultats du réseau"):
    """
    Affiche le réseau pandapower dans une fenêtre locale Matplotlib
    avec les bus, lignes, transformateurs, générateurs, charges et tous leurs noms.
    """
    has_results = hasattr(net, "res_bus") and not net.res_bus.empty

    fig, ax = plt.subplots(figsize=(15, 10))
    ax.set_title(titre, fontsize=14, fontweight="bold", pad=15)

    # 1. Lignes (colorées selon leur taux de charge si résultats disponibles)
    if has_results:
        lc = plot.create_line_collection(
            net,
            use_bus_geodata=True,
            cmap="YlOrRd",
            norm=plt.Normalize(vmin=0, vmax=100),
            linewidths=2.0,
            zorder=1,
        )
        cbar_line = plt.colorbar(lc, ax=ax, fraction=0.025, pad=0.02)
        cbar_line.set_label("Charge lignes (%)")
    else:
        lc = plot.create_line_collection(
            net, use_bus_geodata=True, color="grey", linewidths=1.8, zorder=1
        )
    ax.add_collection(lc)

    # 2. Transformateurs
    tc_lines, tc_circles = plot.create_trafo_collection(
        net, size=0.14, color="purple", linewidths=1.8, zorder=3
    )
    ax.add_collection(tc_lines)
    ax.add_collection(tc_circles)

    # 3. Générateurs et Charges
    gen_patches, gen_lines = plot.create_gen_collection(
        net, size=0.18, color="forestgreen", orientation=0, zorder=4
    )
    ax.add_collection(gen_patches)
    ax.add_collection(gen_lines)

    #load_patches, load_lines = plot.create_load_collection(
    #    net, size=0.16, color="crimson", orientation=3.14159, zorder=4
    #)
    #ax.add_collection(load_patches)
    #ax.add_collection(load_lines)

    # 4. Nœuds / Bus (colorés selon leur niveau de tension nominal)
    couleurs_tension = {380.0: "#1f77b4", 150.0: "#ff7f0e", 20.0: "#2ca02c", 15.0: "#d62728"}
    bus_colors = [couleurs_tension.get(vn, "black") for vn in net.bus["vn_kv"]]
    bc = plot.create_bus_collection(
        net, size=0.10, color=bus_colors, patch_type="circle", zorder=5
    )
    ax.add_collection(bc)

    # 5. Étiquettes textuelles : Noms des bus + valeurs V (si résolu)
    for idx, row in net.bus.iterrows():
        x, y = _get_bus_xy(net, idx)
        if has_results and idx in net.res_bus.index:
            vm = net.res_bus.loc[idx, "vm_pu"]
            label = f"{row['name']}\n({vm:.3f} pu)"
        else:
            label = f"{row['name']} ({int(row['vn_kv'])}kV)"

        ax.text(
            x, y + 0.14, label,
            fontsize=8, fontweight="bold", color="#111111",
            ha="center", va="bottom",
            bbox=dict(boxstyle="round,pad=0.15", facecolor="white", alpha=0.75, edgecolor="none"),
            zorder=6,
        )

    # 6. Étiquettes textuelles : Noms et puissances des Générateurs
    for idx, row in net.gen.iterrows():
        x, y = _get_bus_xy(net, row["bus"])
        if has_results and idx in net.res_gen.index:
            p = net.res_gen.loc[idx, "p_mw"]
            q = net.res_gen.loc[idx, "q_mvar"]
            label = f"GEN {row['name']}\n{p:.1f} MW / {q:.1f} Mvar"
        else:
            label = f"GEN {row['name']} ({row['p_mw']:.0f} MW)"

        ax.text(
            x + 0.22, y + 0.25, label,
            fontsize=7.5, color="darkgreen", fontweight="bold",
            ha="left", va="bottom",
            bbox=dict(boxstyle="round,pad=0.15", facecolor="#e8f5e9", alpha=0.85, edgecolor="forestgreen"),
            zorder=7,
        )

    # 7. Étiquettes textuelles : Noms et puissances des Charges
    #for idx, row in net.load.iterrows():
    #    x, y = _get_bus_xy(net, row["bus"])
    #    if has_results and idx in net.res_load.index:
    #        p = net.res_load.loc[idx, "p_mw"]
    #        label = f"LOAD {row['name']}: {p:.0f} MW"
    #    else:
    #        label = f"LOAD {row['name']}: {row['p_mw']:.0f} MW"

    #    ax.text(
    #        x, y - 0.26, label,
    #        fontsize=7, color="darkred",
    #        ha="center", va="top",
    #        bbox=dict(boxstyle="round,pad=0.12", facecolor="#ffebee", alpha=0.85, edgecolor="crimson"),
    #        zorder=7,
    #    )

    # 8. Étiquettes des Transformateurs
    #for idx, row in net.trafo.iterrows():
    #    x1, y1 = _get_bus_xy(net, row["hv_bus"])
    #    x2, y2 = _get_bus_xy(net, row["lv_bus"])
    #    xm, ym = (x1 + x2) / 2, (y1 + y2) / 2
    #    if has_results and idx in net.res_trafo.index:
    #        ld = net.res_trafo.loc[idx, "loading_percent"]
    #        label = f"{row['name']}\n({ld:.0f}%)"
    #    else:
    #        label = f"{row['name']}"

    #    ax.text(
    #        xm, ym, label,
    #        fontsize=6.5, color="indigo",
    #        ha="center", va="center",
    #        bbox=dict(boxstyle="round,pad=0.1", facecolor="#f3e5f5", alpha=0.75, edgecolor="none"),
    #        zorder=6,
    #    )

    # 9. Étiquettes des Lignes
    # for idx, row in net.line.iterrows():
    #     x1, y1 = _get_bus_xy(net, row["from_bus"])
    #     x2, y2 = _get_bus_xy(net, row["to_bus"])
    #     xm, ym = (x1 + x2) / 2, (y1 + y2) / 2
    #     ax.text(
    #         xm, ym, row["name"].replace("'", ""),
    #         fontsize=6.5, color="#444444",
    #         ha="center", va="center",
    #         zorder=2,
    #     )

    # Légende
    legende = [
        Line2D([0], [0], marker="o", color="w", label="Bus 380 kV", markerfacecolor="#1f77b4", markersize=9),
        Line2D([0], [0], marker="o", color="w", label="Bus 150 kV", markerfacecolor="#ff7f0e", markersize=9),
        Line2D([0], [0], marker="o", color="w", label="Bus 20 kV", markerfacecolor="#2ca02c", markersize=9),
        Line2D([0], [0], marker="o", color="w", label="Bus 15 kV", markerfacecolor="#d62728", markersize=9),
        Line2D([0], [0], marker="o", color="w", label="Générateur", markerfacecolor="forestgreen", markersize=10),
        Line2D([0], [0], marker="v", color="w", label="Charge", markerfacecolor="crimson", markersize=10),
    ]
    ax.legend(handles=legende, loc="upper right", fontsize=8.5, framealpha=0.9)

    ax.autoscale_view()
    ax.set_aspect("equal", adjustable="datalim")
    ax.grid(True, linestyle="--", alpha=0.3)
    plt.tight_layout()
    plt.show()