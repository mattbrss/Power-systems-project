import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import copy
import pandas as pd
import pandapower as pp
import Fixed_script.cigre_net as cn
import part6min as p6m
from plot_network import afficher_reseau_local


pd.set_option("display.width", 200)
pd.set_option("display.max_columns", None)


# =====================================================
# 6.1 : 
# =====================================================
# =====================================================
# 6.2 : 
# =====================================================

# Systeme de base
net_base = copy.deepcopy(cn.net)
pp.runpp(net_base)   # le slack (G6) ajuste sa puissance pour équilibrer les pertes

base = net_base.res_gen[["p_mw", "q_mvar"]].rename(
    columns={"p_mw": "P_base", "q_mvar": "Q_base"})

# Système avec cout linéaire
net_opf = copy.deepcopy(p6m.net)
pp.runopp(net_opf)

opf = net_opf.res_gen[["p_mw", "q_mvar"]].rename(
    columns={"p_mw": "P_opf", "q_mvar": "Q_opf"})


# =====================================================
# Tableau de comparaison
# =====================================================
comp = base.join(opf)
comp.insert(0, "name", cn.net.gen["name"])
comp["max_p_mw"] = cn.net.gen["max_p_mw"]
comp["dP_mw"] = comp["P_opf"] - comp["P_base"]

print(comp.round(1))

pertes_base = net_base.res_line.pl_mw.sum() + net_base.res_trafo.pl_mw.sum()
pertes_opf = net_opf.res_line.pl_mw.sum() + net_opf.res_trafo.pl_mw.sum()

print("\nTotal produit base :", round(comp["P_base"].sum(), 1), "MW")
print("Total produit OPF  :", round(comp["P_opf"].sum(), 1), "MW")
print("Pertes base        :", round(pertes_base, 1), "MW")
print("Pertes OPF         :", round(pertes_opf, 1), "MW")
print("Coût OPF           :", round(net_opf.res_cost, 1), "€/h")

# # Coût du cas de base avec les mêmes prix
# cout_base = sum(net_base.res_gen.p_mw[i] * costs[i] for i in net_base.gen.index)
# print("Coût cas de base   :", round(cout_base, 1), "€/h")

# =====================================================
# Vérification des contraintes (OPF)
# =====================================================
print("\nCharge max lignes  :", round(net_opf.res_line.loading_percent.max(), 1), "%")
print("Charge max trafos  :", round(net_opf.res_trafo.loading_percent.max(), 1), "%")
print("Tension min/max    :", round(net_opf.res_bus.vm_pu.min(), 3),
      "/", round(net_opf.res_bus.vm_pu.max(), 3), "pu")

# ====================================================
# Affichage du réseau avec les résultats de l'OPF
# ====================================================
afficher_reseau_local(net_opf, titre="Résultats OPF - Partie 6.1")
