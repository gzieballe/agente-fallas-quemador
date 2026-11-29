"""Diagrama del control de combustión en cascada (figuras/controlador_cascada.png).

Notación según docs/notacion.md. Estructura según especificacion_controlador.md v1.0,
secciones 3 y 4. Los textos en naranjo marcan dónde entran las perturbaciones.
"""
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
plt.rcParams["font.family"]="DejaVu Sans"
INK="#33415a"
PERT="#9a5a1c"
C={"ctl":("#eef2f8","#3b4a63"),"pl":("#e6f2ea","#2f6b45"),"ext":("#ffffff","#7a8699")}
fig,ax=plt.subplots(figsize=(16,8.6),dpi=150); ax.set_xlim(0,17.4); ax.set_ylim(0,9.2); ax.axis("off")
W,H=2.4,1.05
def box(x,y,t,k,w=W,h=H):
    f,e=C[k]; ax.add_patch(FancyBboxPatch((x-w/2,y-h/2),w,h,boxstyle="round,pad=0.02,rounding_size=0.15",fc=f,ec=e,lw=1.6))
    ax.text(x,y,t,ha="center",va="center",fontsize=11.5,color="#1d2533")
def path(pts,label=None,lp=None,dashed=False,ha="center",va="bottom"):
    xs,ys=zip(*pts); ls="--" if dashed else "-"
    ax.plot(xs[:-1]+(xs[-1],),ys[:-1]+(ys[-1],),ls,color=INK,lw=1.5)
    ax.annotate("",xy=pts[-1],xytext=pts[-2],arrowprops=dict(arrowstyle="-|>",color=INK,lw=1.5,mutation_scale=16,linestyle=ls))
    if label: ax.text(*lp,label,fontsize=10.5,ha=ha,va=va,color="#1d2533")
def pert(x,y,t,ha="center",va="center"):
    ax.text(x,y,t,fontsize=11,ha=ha,va=va,color=PERT,fontweight="bold")
# nodes
dem=(1.4,5); raz=(4.4,5); sel=(8.0,5); air=(11.4,6.5); gas=(11.4,3.5); hog=(14.4,5); ana=(14.4,7.9); pi=(4.4,7.9); med=(11.4,1.2)
box(*dem,"Demanda\nde fuego $D_k$","ext",w=2.0)
box(*raz,"Razón aire/gas\n$\\hat{R}_{\\mathrm{st}}\\,\\lambda_{\\mathrm{sp},k}$","ctl")
box(*sel,"Selectores de\nlímites cruzados\n(mín / máx)","ctl",h=1.3)
box(*air,"Lazo de caudal de aire\n(primer orden, $\\tau_A$)","pl",w=2.8)
box(*gas,"Lazo de caudal de gas\n(primer orden, $\\tau_F$)","pl",w=2.8)
box(*hog,"Hogar\n($\\lambda_k$, mezcla $\\tau_H$)","pl",w=2.2)
box(*ana,"Analizador de $\\mathrm{O_2}$\n(retardo $\\theta$, $\\tau_M$)","pl",w=2.6)
box(*pi,"Corrección de $\\mathrm{O_2}$\nsolo integral, $K_I$\nlimitador $|u_k| \\leq L$","ctl",w=2.6,h=1.3)
box(*med,"Medidores de caudal\nde gas y aire","pl",w=2.8)
# edges
path([(2.4,5),(3.2,5)])
path([(5.6,5),(6.8,5)],"$P_{kF}$, $P_{kA}$",(6.2,5.12))
path([(9.2,5.3),(9.4,5.3),(9.4,6.5),(10.0,6.5)],"$C_{kA}$",(9.45,6.6),ha="left")
path([(9.2,4.7),(9.4,4.7),(9.4,3.5),(10.0,3.5)],"$C_{kF}$",(9.45,3.6),ha="left")
path([(12.8,6.5),(13.7,6.5),(13.7,5.52)],"$A_k$",(13.25,6.6))
path([(12.8,3.5),(13.7,3.5),(13.7,4.48)],"$F_k$",(13.25,3.6))
path([(14.4,5.52),(14.4,7.38)],"$H_k$",(14.52,6.45),ha="left",va="center")
path([(13.1,7.9),(5.7,7.9)],"$\\tilde{M}_k = M_k + b_{kM}$",(9.4,8.0))
path([(4.4,7.25),(4.4,5.52)],"$u_k$ ajusta $\\lambda_{\\mathrm{sp},k}$",(4.52,6.4),ha="left",va="center")
path([(13.1,6.5),(13.1,1.2),(12.8,1.2)],dashed=True)
path([(11.4,2.97),(11.4,1.73)],dashed=True)
path([(10.0,1.2),(8.0,1.2),(8.0,4.35)],"$\\tilde{F}_k$ y $\\tilde{A}_k$",(9.0,1.3))
# entradas de perturbaciones
pert(11.4,7.25,"$s_k$")
pert(15.75,5,"$c_k$",ha="left")
pert(14.4,8.65,"$b_{kM}$")
pert(11.4,0.45,"$b_{kF}$, $b_{kA}$")
# legend
lx,ly=0.3,1.9
ax.text(lx,ly+0.55,"Leyenda",fontsize=11,color="#1d2533",fontweight="bold")
for i,(k,t) in enumerate([("ctl","Controlador"),("pl","Planta")]):
    f,e=C[k]; y=ly-i*0.5
    ax.add_patch(FancyBboxPatch((lx,y-0.15),0.45,0.3,boxstyle="round,pad=0.01,rounding_size=0.06",fc=f,ec=e,lw=1.4))
    ax.text(lx+0.6,y,t,fontsize=10.5,va="center",color="#1d2533")
ax.plot([lx,lx+0.45],[ly-1.0,ly-1.0],"--",color=INK,lw=1.4); ax.text(lx+0.6,ly-1.0,"Señal de medición",fontsize=10.5,va="center")
ax.text(lx+0.22,ly-1.5,"$c_k$",fontsize=10.5,ha="center",va="center",color=PERT,fontweight="bold"); ax.text(lx+0.6,ly-1.5,"Entrada de perturbación",fontsize=10.5,va="center")
ax.text(8.7,9.0,"Esquema de control de combustión en cascada",ha="center",fontsize=14,fontweight="bold",color="#1d2533")
salida = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "figuras" / "controlador_cascada.png"
salida.parent.mkdir(parents=True, exist_ok=True)
plt.savefig(salida, bbox_inches="tight", facecolor="white")
