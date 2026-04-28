import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# =========================
# FUNCIÓN ROBUSTA → MINUTOS
# =========================

def convertir_a_minutos(x):
    try:
        if pd.isna(x):
            return np.nan

        if hasattr(x, "hour"):
            return x.hour*60 + x.minute + x.second/60

        if isinstance(x, (int, float)):
            return float(x) * 24 * 60

        x = str(x).strip().lower()
        x = x.replace("a. m.", "am").replace("p. m.", "pm")

        t = pd.to_datetime(x, errors='coerce')
        if pd.isna(t):
            return np.nan

        return t.hour*60 + t.minute + t.second/60

    except:
        return np.nan


# =========================
# PROCESAR HOJA
# =========================

def procesar_hoja(df):

    df["llegada"] = df["Hora llegada"].apply(convertir_a_minutos)
    df["inicio"] = df["Hora inicio servicio"].apply(convertir_a_minutos)
    df["salida"] = df["Hora salida"].apply(convertir_a_minutos)

    df = df.dropna(subset=["llegada", "inicio", "salida"])
    df = df.sort_values(by="llegada")

    df["espera"] = df["inicio"] - df["llegada"]
    df["servicio"] = df["salida"] - df["inicio"]
    df["sistema"] = df["salida"] - df["llegada"]

    return df


# =========================
# FUNCIÓN TASAS
# =========================

def obtener_tasas(df, mu_manual=None):
    interarrivals = np.diff(df["llegada"])
    lam = 1 / np.mean(interarrivals)

    if mu_manual is not None:
        mu = mu_manual
    else:
        mu = 1 / np.mean(df["servicio"])

    return lam, mu


# =========================
# CARGAR ARCHIVO
# =========================

archivo = "plantilla_teoria_colas.xlsx"

df_baja = procesar_hoja(pd.read_excel(archivo, sheet_name=0))
df_alta = procesar_hoja(pd.read_excel(archivo, sheet_name=1))

# =========================
# VALORES μ
# =========================

mu_dia1 = 0.552   # baja demanda
mu_dia2 = 0.542   # alta demanda

# =========================
# CALCULAR TASAS
# =========================

lam1, mu1 = obtener_tasas(df_baja, mu_manual=mu_dia1)
lam2, mu2 = obtener_tasas(df_alta, mu_manual=mu_dia2)

rho1 = lam1 / mu1
rho2 = lam2 / mu2

# =========================
# RESULTADOS
# =========================

print("\n=== DÍA 1 (BAJA DEMANDA) ===")
print(f"λ: {lam1:.4f}")
print(f"μ: {mu1:.4f}")
print(f"ρ: {rho1:.2%}")
print(f"Espera promedio: {df_baja['espera'].mean():.2f} min")

print("\n=== DÍA 2 (ALTA DEMANDA) ===")
print(f"λ: {lam2:.4f}")
print(f"μ: {mu2:.4f}")
print(f"ρ: {rho2:.2%}")
print(f"Espera promedio: {df_alta['espera'].mean():.2f} min")


# =========================
# 1. CLIENTES EN COLA VS TIEMPO
# =========================

def cola_en_tiempo(df):
    cola = []
    tiempos = df["llegada"].values

    for t in tiempos:
        en_cola = ((df["llegada"] <= t) & (df["inicio"] > t)).sum()
        cola.append(en_cola)

    return tiempos, cola

t1, c1 = cola_en_tiempo(df_baja)
t2, c2 = cola_en_tiempo(df_alta)

plt.figure(figsize=(10,5))
plt.plot(t1, c1, label="Baja demanda")
plt.plot(t2, c2, label="Alta demanda")
plt.title("Clientes en cola vs tiempo")
plt.xlabel("Tiempo (min)")
plt.ylabel("Clientes en cola")
plt.legend()
plt.grid()
plt.show()


# =========================
# 2. UTILIZACIÓN vs CAJERAS
# =========================

cajeras = np.arange(1, 11)
rho_vals = lam2 / (cajeras * mu2)

plt.figure(figsize=(10,5))

plt.plot(cajeras, rho_vals, marker='o')

plt.axhline(y=1, linestyle='--')
plt.axhline(y=0.6, linestyle='--')

plt.fill_between(cajeras, 0.6, 0.85, alpha=0.2)

for x, y in zip(cajeras, rho_vals):
    plt.text(x, y+0.02, f"{y:.2f}", ha='center')

plt.title("Utilización vs número de cajeras")
plt.xlabel("Número de cajeras")
plt.ylabel("Utilización (ρ)")
plt.grid()
plt.show()


# =========================
# 3. DISTRIBUCIÓN ACUMULADA
# =========================

def cdf(data):
    x = np.sort(data)
    y = np.arange(1, len(x)+1) / len(x)
    return x, y

x1, y1 = cdf(df_baja["espera"])
x2, y2 = cdf(df_alta["espera"])

plt.figure(figsize=(10,5))
plt.plot(x1, y1, label="Baja demanda")
plt.plot(x2, y2, label="Alta demanda")
plt.title("Distribución acumulada del tiempo de espera")
plt.xlabel("Tiempo (min)")
plt.ylabel("Probabilidad acumulada")
plt.legend()
plt.grid()
plt.show()


# =========================
# 4. TIEMPO PROMEDIO
# =========================

esperas = [df_baja["espera"].mean(), df_alta["espera"].mean()]

plt.figure(figsize=(8,5))
plt.bar(["Baja", "Alta"], esperas)
plt.title("Tiempo promedio de espera")
plt.ylabel("Minutos")
plt.show()


# =========================
# 5. SLIDER INTERACTIVO
# =========================

try:
    from ipywidgets import interact

    def grafica_utilizacion(cajeras):
        rho = lam2 / (cajeras * mu2)

        plt.figure(figsize=(8,5))
        plt.scatter(cajeras, rho)

        plt.axhline(y=1, linestyle='--')
        plt.axhline(y=0.6, linestyle='--')

        x = np.arange(1, 11)
        plt.fill_between(x, 0.6, 0.85, alpha=0.2)

        plt.title(f"Utilización con {cajeras} cajeras")
        plt.xlabel("Número de cajeras")
        plt.ylabel("Utilización (ρ)")
        plt.ylim(0,1.2)
        plt.grid()
        plt.show()

    interact(grafica_utilizacion, cajeras=(1,10))

except:
    print("\n(Slider disponible solo en Jupyter)")
