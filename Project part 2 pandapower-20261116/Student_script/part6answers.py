import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import copy
import pandas as pd
import pandapower as pp
import Fixed_script.cigre_net as cn
import part6min as p6m
import part6flex as p6f
import part6gens as p6g
from plot_network import afficher_reseau_local
from pandapower.pypower.makeYbus import makeYbus
import matplotlib.pyplot as plt
#from part6brute import find_best_permutation

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", None)


# =====================================================
# 6.1 : All generators with similar cost functions
# =====================================================
print("=" * 65)
print("6.1 : ALL GENERATORS WITH SIMILAR COST FUNCTIONS (60 €/MWh)")
print("=" * 65)
# 6.1.1. ----------------------------------------------
print("6.1.1. Which generators will produce more or less than others? What quantity is actually optimised if they all have the same cost function?")
print("\n ANSWER: The one's closer to the load will produce more than the one's further away. The quantity optimised is the total production cost, which is the same for all generators. By closer we mean the electrical distance, which is influenced by the network topology and impedances of the lines and transformers between them. Generators that are electrically closer to the load will have lower losses and therefore will be more economical to dispatch.")
# 6.1.2. ----------------------------------------------
print("\n6.1.2. Give the power production of each generator. Do the results seem relevant with your insights from previous question?")
# Système avec coût linéaire identique (Optimal Power Flow)
net_opf = copy.deepcopy(p6m.net)
pp.runopp(net_opf)
# Construction du tableau complet des résultats OPF
opf_df = net_opf.res_gen[["p_mw", "q_mvar", "vm_pu"]].rename(
    columns={"p_mw": "P_opf (MW)", "q_mvar": "Q_opf (Mvar)", "vm_pu": "V (pu)"}
)
opf_df.insert(0, "Bus", net_opf.gen["name"])
opf_df.insert(1, "Vn (kV)", net_opf.bus.loc[net_opf.gen["bus"], "vn_kv"].values)
opf_df["P_max (MW)"] = net_opf.gen["max_p_mw"]
opf_df["Utilisation (%)"] = (opf_df["P_opf (MW)"] / opf_df["P_max (MW)"]) * 100.0

print("\n--- Production des générateurs (OPF - 60 €/MWh) ---")
print(opf_df.round(2))

# Bilan global des puissances, pertes et coût
p_gen_tot = opf_df["P_opf (MW)"].sum()
p_load_tot = net_opf.res_load["p_mw"].sum()
p_pertes = net_opf.res_line["pl_mw"].sum() + net_opf.res_trafo["pl_mw"].sum()

print("\n--- Bilan global du réseau ---")
print(f"Production active totale  : {p_gen_tot:.2f} MW")
print(f"Consommation totale       : {p_load_tot:.2f} MW")
print(f"Pertes actives totales    : {p_pertes:.2f} MW ({p_pertes / p_gen_tot * 100:.2f} %)")
print(f"Coût total de production  : {net_opf.res_cost:.2f} €/h")
print(f"Tension min / max         : {net_opf.res_bus['vm_pu'].min():.3f} / {net_opf.res_bus['vm_pu'].max():.3f} pu")
print(f"Charge max lignes / trafos: {net_opf.res_line['loading_percent'].max():.1f} % / {net_opf.res_trafo['loading_percent'].max():.1f} %")

print("\nANSWER: The generators closer to the load are producing more in % of their capacity than the ones further away, which is consistent with the previous answer. The total production cost is optimised, and since all generators have the same cost function, they are dispatched based on their location relative to the load. Or in other words to supply the load we first want to use the generators that are closer to the load. This is why they produce more than the ones further away.")
print("\nFor example we can compute the resistance between each generator and the load bus N203 :")
net_tmp = copy.deepcopy(net_opf)
pp.runpp(net_tmp)

Ybus = net_tmp._ppc["internal"]["Ybus"].toarray()
Zbus = np.linalg.inv(Ybus)
bus_lookup = net_tmp._pd2ppc_lookups["bus"]

# Index du bus de la charge N203
bus_n203_pd = net_tmp.load.loc[net_tmp.load["name"] == "N203", "bus"].values[0]
i = bus_lookup[bus_n203_pd]

print(f"{'Générateur':<10} | {'R_eq (pu)':<12} | {'X_eq (pu)':<12} | {'|Z_eq| (pu)':<12}")
print("-" * 55)

for idx, gen in net_tmp.gen.iterrows():
    j = bus_lookup[gen["bus"]]
    Z_eq = Zbus[i, i] + Zbus[j, j] - 2 * Zbus[i, j]
    print(f"{gen['name']:<10} | {Z_eq.real:<12.5f} | {Z_eq.imag:<12.5f} | {abs(Z_eq):<12.5f}")

print("And so the M2 generator will be prioritized over M1, M3, M4, M5 and M6 because it has the lowest equivalent resistance to the load bus N203 as long as we don't reach its maximum capacity. The same reasoning can be applied to the other generators.")

# 6.1.3. ----------------------------------------------
print("\n6.1.3. Explain with your own words the differences between a Power Flow and anOptimal Power Flow.")
print("\nANSWER: A Power Flow is a simulation of the network that calculates the voltages, currents, and power flows in the network based on the given loads and generation. An Optimal Power Flow is an optimization problem that finds the best operating point of the network that minimizes the total production cost while satisfying all constraints (voltage limits, line limits, etc.).")
# 6.1.4. ----------------------------------------------
print("\n6.1.4. Compare the production of the generators in both cases (Power Flow vs. Optimal Power Flow). How are they different ? \n")
# Système de base (Power Flow)
net_base = copy.deepcopy(cn.net)
pp.runpp(net_base)  # le slack (G6) ajuste sa puissance pour équilibrer les pertes
base_df = net_base.res_gen[["p_mw", "q_mvar"]].rename(
    columns={"p_mw": "P_base", "q_mvar": "Q_base"}
)
# Tableau de comparaison PF vs OPF
comp = base_df.join(opf_df)
comp.insert(0, "name", cn.net.gen["name"])
comp["max_p_mw"] = cn.net.gen["max_p_mw"]
comp["dP_mw"] = comp["P_opf (MW)"] - comp["P_base"]
print(comp.round(1))
pertes_base = net_base.res_line.pl_mw.sum() + net_base.res_trafo.pl_mw.sum()
pertes_opf = net_opf.res_line.pl_mw.sum() + net_opf.res_trafo.pl_mw.sum()
cout_base_60 = comp["P_base"].sum() * 60.0

print(f"\nTotal produit base : {comp['P_base'].sum():.1f} MW")
print(f"Total produit OPF  : {comp['P_opf (MW)'].sum():.1f} MW")
print(f"Pertes base        : {pertes_base:.1f} MW")
print(f"Pertes OPF         : {pertes_opf:.1f} MW (gain de {pertes_base - pertes_opf:.1f} MW)")
print(f"Coût cas de base   : {cout_base_60:.1f} €/h")
print(f"Coût OPF           : {net_opf.res_cost:.1f} €/h (économie de {cout_base_60 - net_opf.res_cost:.1f} €/h)")

print(f"\nCharge max lignes  : {net_opf.res_line.loading_percent.max():.1f} %")
print(f"Charge max trafos  : {net_opf.res_trafo.loading_percent.max():.1f} %")
print(f"Tension min/max    : {net_opf.res_bus.vm_pu.min():.3f} / {net_opf.res_bus.vm_pu.max():.3f} pu")

print("\nANSWER: The production of the generators is different in the two cases. In the base case, the generators are dispatched based on their location relative to the load, while in the OPF case, they are dispatched based on their cost functions and because it is linear the OPF minimizes the total production cost. The OPF case results in lower losses and lower total production cost compared to the base case.")
# =====================================================
# 6.2 : Flexible load (Node N203)
# =====================================================
print("\n" + "=" * 65)
print("6.2 : FLEXIBLE LOAD (NODE N203)")
print("=" * 65)
# 6.2.1. ----------------------------------------------
print("6.2.1. How can you convert this load into a flexible load? What can be done to maximise its consumption?")
print("\nANSWER: To convert this load into a flexible load, we can set its 'controllable' attribute to True and define its minimum and maximum active power limits. To maximise its consumption, we can associate a negative cost function with it which needs to be greater than the cost of the generators (e.g., the cost of the most expensive generator + a margin to account for the power losses between the generator and the load). This way, the OPF will try to increase the load consumption as much as possible within its limits to minimise the total cost of the system. This method allows us to model the econnommical gain of having a factory that produces more steel.")
print("\nThis method consider that we can increase the active power consumption of the load without any additional reactive power cosumption which is not realistic in practice except if the factory is equipped with power factor correction devices like static VAR compensators or synchronous condensers. In practice, we would need to consider the reactive power consumption of the load as well and set its limits accordingly.")
# 6.2.2. ----------------------------------------------
print('6.2.2. Does the power consumption of Node N203 reach the upper limit (540 MW)?\n')
net_flex = copy.deepcopy(p6f.net)
nx_name = "N203"
idx_nx = net_flex.load[net_flex.load["name"] == nx_name].index[0]

pp.runopp(net_flex)
print(f"Puissance active fournie à {nx_name}   : {net_flex.res_load.loc[idx_nx, 'p_mw']:.2f} MW (limite max = 540.00 MW)")
print(f"Puissance réactive fournie à {nx_name} : {net_flex.res_load.loc[idx_nx, 'q_mvar']:.2f} Mvar")
print(f"Tension au bus {nx_name}               : {net_flex.res_bus.loc[net_flex.load.loc[idx_nx, 'bus'], 'vm_pu']:.3f} pu")

res_trafo_flex = net_flex.res_trafo.join(net_flex.trafo["name"])
print("Top 3 transformateurs les plus chargés :")
print(res_trafo_flex[["name", "loading_percent"]].sort_values("loading_percent", ascending=False).head(3).round(2))
print("\nANSWER: No it reaches about 490MW because the only transformer that connects the load to the rest of the network is T4 (N203-N202) which has a maximum loading of 500MW. Why 490MW and not 500MW? Because 500MW is the apparent power limit of the transformer and the load is consuming both active and reactive power. In addition this node is equipped with a 45MVAr shunt which will be activated to provide reactive power support to the load which lead to a possible increase of the active power consumption. In fact if we compute S = sqrt(P^2 + Q^2) we get S = sqrt(490^2 + (180-45)^2) = 508MW which is just over the apparent power limit of the transformer.")
print("\nWe can also see that transformers M4N103 and M5N105 are also heavily loaded because they are the only transformers that connect the generators M4 and M5 to the rest of the network and those generators are producing a lot of power to supply the load N203. The OPF is trying to minimise the total cost of the system by dispatching the generators that are closest to the load and have the lowest cost functions.")

# =====================================================
# 6.3 : All generators with different cost functions
# =====================================================
print("\n" + "=" * 65)
print("6.3: All generators with different cost functions")
print("=" * 65)
# 6.3.1. ---------------------------------------------
print("\n6.3.1. What is total cost of the system? Do the results (power produced e.g.) seem consistent?")
net_gens = copy.deepcopy(p6g.net)
pp.runopp(net_gens)

# Paramètres des courbes a*(x - x0)^2 + c
params_63 = [
    ("G1 (M1)",  0.001,     350, 20),
    ("G2 (M2)",  4.622e-4,  375, 25),
    ("G3 (M3)",  5.625e-4,  400, 30),
    ("G4 (M4)",  9.876e-5,  450, 40),
    ("G5 (M5)",  2.8e-4,    500, 10),
    ("G6 (M6)",  2.81e-4,   550,  5),
    ("G7 (N12)", 3.04e-5,   575, 15),
    ("G8 (N14)", 5.555e-4,  600, 35),
]

df_631 = net_gens.res_gen[["p_mw", "q_mvar", "vm_pu"]].copy()
df_631.insert(0, "name", net_gens.gen["name"])
df_631["P_max"] = net_gens.gen["max_p_mw"]
df_631["x0_cible"] = [p[2] for p in params_63]
df_631["ecart_x0"] = df_631["p_mw"] - df_631["x0_cible"]
df_631["cout_gen_eur_h"] = [
    params_63[i][1] * (df_631.loc[i, "p_mw"] - params_63[i][2]) ** 2 + params_63[i][3]
    for i in range(8)
]
df_631["cout_min_eur_h"] = [p[3] for p in params_63]
print(df_631.round(2))
print("*x0_cible* is the target value of the generator, it's the minimum of the cost function.")
print(f"\nTotal produit (6.3.1) : {df_631['p_mw'].sum():.2f} MW")
print(f"Coût total (6.3.1)    : {net_gens.res_cost:.2f} €/h")
# plot all cost functions, their minimum and the operating points of the generators
def plot_cost_functions(params, df):
    """
    Params:
        params: list of tuples (name, a, x0, c) for each generator
        df: dataframe with the results of the generators
    """
    plt.figure(figsize=(10, 6))
    x = np.linspace(0, 1000, 1000)
    for i, (name, a, x0, c) in enumerate(params):
        y = a * (x - x0) ** 2 + c
        plt.plot(x, y, label=name)
        plt.scatter(df.loc[i, "p_mw"], df.loc[i, "cout_gen_eur_h"], color="red", zorder=5) # plot the operating point of the generator
        plt.scatter(x0, c, color="green", zorder=5) # plot the minimum of the cost function
    plt.xlabel("Power (MW)")
    plt.ylabel("Cost (€/h)")
    plt.title("Generator Cost Functions")
    plt.legend()
plot_cost_functions(params_63, df_631)

print("\nANSWER: The total cost of the system is 185.73 €/h we produce 3527.40 MW which is 31.81MW more than the system that optimizes the losses (6.1.2). The results seem consistent because the generators with lower cost functions are producing more than the ones with higher cost functions even if they are further away from the load. The generators G4 and G5 are producing less than their target values because they have lower maximum power limits than their target values. The generators G1, G2, G3, G6, G7 and G8 are producing more than their target values because they have higher maximum power limits than their target values.")
# 6.3.2. ---------------------------------------------
print("\n6.3.2. Find a better (not the best one, just a better one) agency of the cost functions in order to reduce the cost of production. Explain your methodology. What is the new total cost of the system?")
net_gens_opt = copy.deepcopy(p6g.net)
net_gens_opt.poly_cost.drop(net_gens_opt.poly_cost.index, inplace=True)

# Réattribution logique des courbes f_Gi aux générateurs :
attribution = {
    0: params_63[5],  # M1  (Pmax=850)  <- G6 
    1: params_63[7],  # M2  (Pmax=850)  <- G8 
    2: params_63[1],  # M3  (Pmax=405)  <- G2 
    3: params_63[6],  # M4  (Pmax=270)  <- G7
    4: params_63[0],  # M5  (Pmax=405)  <- G1
    5: params_63[4],  # M6  (Pmax=850)  <- G5 
    6: params_63[3],  # N12 (Pmax=5000) <- G4 
    7: params_63[2],  # N14 (Pmax=2450) <- G3
}

for gen_idx, (_, a, x0, c) in attribution.items():
    pp.create_poly_cost(
        net_gens_opt,
        gen_idx,
        "gen",
        cp2_eur_per_mw2=a,
        cp1_eur_per_mw=-2 * a * x0,
        cp0_eur=a * (x0 ** 2) + c,
    )

pp.runopp(net_gens_opt)

df_632 = net_gens_opt.res_gen[["p_mw", "q_mvar", "vm_pu"]].copy()
df_632.insert(0, "name", net_gens_opt.gen["name"])
df_632["P_max"] = net_gens_opt.gen["max_p_mw"]
df_632["courbe_attribuee"] = [attribution[i][0] for i in range(8)]
df_632["x0_cible"] = [attribution[i][2] for i in range(8)]
df_632["ecart_x0"] = df_632["p_mw"] - df_632["x0_cible"]
df_632["cout_gen_eur_h"] = [
    attribution[i][1] * (df_632.loc[i, "p_mw"] - attribution[i][2]) ** 2 + attribution[i][3]
    for i in range(8)
]

print(df_632.round(2))
print("*x0_cible* is the target value of the generator, it's the minimum of the cost function.")
print(f"\nCoût total avant permutation (6.3.1) : {net_gens.res_cost:.2f} €/h")
print(f"Coût total après permutation (6.3.2) : {net_gens_opt.res_cost:.2f} €/h")
print(f"Économie réalisée                    : {net_gens.res_cost - net_gens_opt.res_cost:.2f} €/h")
plot_cost_functions([attribution[i] for i in range(8)], df_632)
plt.title("Generator Cost Functions (6.3.2, after permutation)")
# plt.show()
print("\nANSWER: The new total cost of the system is 183.35 €/h which is 2.38 €/h less than the previous cost of 185.73 €/h.")
afficher_reseau_local(net_opf, titre="Résultats OPF - Partie 6.1")
#afficher_reseau_local(net_flex, titre="Résultats OPF - Partie 6.2")
#afficher_reseau_local(net_gens, titre="Résultats OPF - Partie 6.3.1")
#afficher_reseau_local(net_gens_opt, titre="Résultats OPF - Partie 6.3.2")