"""
Figures of the SQ5 questionnaire (answers of the first submission, typed in this file).
It needs LaTeX, ghostscript and dvipng.
"""
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import pandas as pd
import numpy as np
import os
import datetime

# font = {'family': 'serif', 'serif': ['Times New Roman'], 'weight': 'normal', 'size': 16}

os.makedirs('paper_results/figs/figs_questionnaire', exist_ok=True)


def apply_texture_bars(bars, hatches=("///", "xxx")):
    for bar, hatch in zip(bars, hatches):
        bar.set_hatch(hatch)
        bar.set_edgecolor('#333333')
        bar.set_linewidth(0.8)

# Especificar la ruta base del proyecto y la salida deseada
base_path = "data/data_collection"


def configure_plot_style():

    """Configure matplotlib to use LaTeX fonts and styling"""

    plt.rcParams.update({

        "text.usetex": True,
        "font.family": "serif",
        "font.serif": ["Computer Modern Roman"],
        "mathtext.fontset": "cm",
        "axes.labelsize": 16,
        "font.size": 16,
        "legend.fontsize": 16,
        "xtick.labelsize": 16,
        "ytick.labelsize": 16

    })
configure_plot_style()
print("LaTeX está activado:", plt.rcParams["text.usetex"])


############################ Questionnaire Plots ############################

#1a Know and day-to-day use of Infrared Device
labels = ["I know it and I work with it.", "I do not know it." , "I know, but I do not work with it."]
sizes = [10, 40, 50] 
colors = ['#6495ED', '#D2691E', '#B0B0B0'] 
hatches = ['//', '\\\\', '']  

fig, ax = plt.subplots(figsize=(5.5, 3.5))  
wedges, texts, autotexts = ax.pie(sizes, labels=None, autopct='%1.2f%%',
                                  colors=colors, startangle=140, pctdistance=0.8,
                                  wedgeprops={'edgecolor': '#4D4D4D', 'linewidth': 2})
i = 0
for wedge in wedges:
    wedge.set_hatch(hatches[i])
    i += 1

total_size = sum(sizes)
for autotext in autotexts:
    autotext.set_color('#333333')
    autotext.set_fontsize(12)  
    autotext.set_weight('bold')
    autotext.set_bbox(dict(facecolor='white', edgecolor='none', boxstyle='round,pad=0.2'))

# ax.set_title(r'a) \textbf{Know and day-to-day use} of a \textbf{Infrared device}',
#              fontsize=11, color='black', pad=1) 
ax.set_title(r'a)', fontsize=20, color='black', pad=1, loc='left')

ax.legend(labels, loc='upper center', bbox_to_anchor=(0.5, 0), fontsize=11, frameon=True, fancybox=True)
plt.tight_layout(pad=0.1)
plt.savefig('paper_results/figs/figs_questionnaire/1a_KnowUse_Infrared.jpg', dpi=300, bbox_inches='tight')


#1b Know and day-to-day use of Webcam Device
labels = ["I know it and I work with it.", "I know, but I do not work with it.", "I do not know it."]
sizes = [80, 20]  
colors = ['#6495ED', '#B0B0B0']  
hatches = ['//', '']  

fig, ax = plt.subplots(figsize=(5.5, 3.5))  
wedges, texts, autotexts = ax.pie(sizes, labels=None, autopct='%1.2f%%',
                                  colors=colors, startangle=140, pctdistance=0.8,
                                  wedgeprops={'edgecolor': '#4D4D4D', 'linewidth': 2})
i = 0
for wedge in wedges:
    wedge.set_hatch(hatches[i])
    i += 1

total_size = sum(sizes)
for autotext in autotexts:
    autotext.set_color('#333333')
    autotext.set_fontsize(12)  
    autotext.set_weight('bold')
    autotext.set_bbox(dict(facecolor='white', edgecolor='none', boxstyle='round,pad=0.2'))

# ax.set_title(r'b) \textbf{Know and day-to-day use} of a \textbf{Webcam device}',
#              fontsize=11, color='black', pad=1) 
ax.set_title(r'b)', fontsize=20, color='black', pad=1, loc='left')
ax.legend(labels, loc='upper center', bbox_to_anchor=(0.5, 0), fontsize=11, frameon=True, fancybox=True)
plt.tight_layout(pad=0.1)
plt.savefig('paper_results/figs/figs_questionnaire/1b_KnowUse_Webcam.jpg', dpi=300, bbox_inches='tight')



#2a Fatigue feeling Infrared Device
labels = ["Yes.", "No.", "Do not Know/Maybe."]
sizes = [60, 30, 10] 
colors = ['#6495ED', '#D2691E', '#B0B0B0'] 
hatches = ['//', '\\\\', '']  

fig, ax = plt.subplots(figsize=(5.5, 3.5))  
wedges, texts, autotexts = ax.pie(sizes, labels=None, autopct='%1.2f%%',
                                  colors=colors, startangle=140, pctdistance=0.8,
                                  wedgeprops={'edgecolor': '#4D4D4D', 'linewidth': 2})
i = 0
for wedge in wedges:
    wedge.set_hatch(hatches[i])
    i += 1

total_size = sum(sizes)
for autotext in autotexts:
    autotext.set_color('#333333')
    autotext.set_fontsize(12)  
    autotext.set_weight('bold')
    autotext.set_bbox(dict(facecolor='white', edgecolor='none', boxstyle='round,pad=0.2'))

# ax.set_title(r'a) \textbf{Fatigue feeling} after experiment with \textbf{Infrared device}',
#              fontsize=11, color='black', pad=1) 
ax.set_title(r'a)', fontsize=20, color='black', pad=1, loc='left')
ax.legend(labels, loc='upper center', bbox_to_anchor=(0.5, 0), fontsize=11, frameon=True, fancybox=True)
plt.tight_layout(pad=0.1)
plt.savefig('paper_results/figs/figs_questionnaire/2a_Fatigue_Infrared.jpg', dpi=300, bbox_inches='tight')

#2b Fatigue feeling Webcam Device
labels = ["Yes.", "No."]
sizes = [30, 70,] 
colors = ['#6495ED', '#D2691E'] 
hatches = ['//', '\\\\',]  

fig, ax = plt.subplots(figsize=(5.5, 3.5))  
wedges, texts, autotexts = ax.pie(sizes, labels=None, autopct='%1.2f%%',
                                  colors=colors, startangle=140, pctdistance=0.8,
                                  wedgeprops={'edgecolor': '#4D4D4D', 'linewidth': 2})
i = 0
for wedge in wedges:
    wedge.set_hatch(hatches[i])
    i += 1

total_size = sum(sizes)
for autotext in autotexts:
    autotext.set_color('#333333')
    autotext.set_fontsize(12)  
    autotext.set_weight('bold')
    autotext.set_bbox(dict(facecolor='white', edgecolor='none', boxstyle='round,pad=0.2'))

# ax.set_title(r'b) \textbf{Fatigue feeling} after experiment with \textbf{Webcam device}',
#              fontsize=11, color='black', pad=1) 
ax.set_title(r'b)', fontsize=20, color='black', pad=1, loc='left')

ax.legend(labels, loc='upper center', bbox_to_anchor=(0.5, 0), fontsize=11, frameon=True, fancybox=True)
plt.tight_layout(pad=0.1)
plt.savefig('paper_results/figs/figs_questionnaire/2b_Fatigue_Webcam.jpg', dpi=300, bbox_inches='tight')



#3a Concentration Level Infrared Device
labels = ["Yes.", "No."]
sizes = [20, 80] 
colors = ['#6495ED', '#D2691E'] 
hatches = ['//', '\\\\',]  

fig, ax = plt.subplots(figsize=(5.5, 3.5))  
wedges, texts, autotexts = ax.pie(sizes, labels=None, autopct='%1.2f%%',
                                  colors=colors, startangle=140, pctdistance=0.8,
                                  wedgeprops={'edgecolor': '#4D4D4D', 'linewidth': 2})
i = 0
for wedge in wedges:
    wedge.set_hatch(hatches[i])
    i += 1

total_size = sum(sizes)
for autotext in autotexts:
    autotext.set_color('#333333')
    autotext.set_fontsize(12)  
    autotext.set_weight('bold')
    autotext.set_bbox(dict(facecolor='white', edgecolor='none', boxstyle='round,pad=0.2'))

# ax.set_title(r'a) \textbf{Concentration level} during experiment due to the use of \textbf{Infrared device}',
#              fontsize=11, color='black', pad=1) 
ax.set_title(r'a)', fontsize=20, color='black', pad=1, loc='left')

ax.legend(labels, loc='upper center', bbox_to_anchor=(0.5, 0), fontsize=11, frameon=True, fancybox=True)
plt.tight_layout(pad=0.1)
plt.savefig('paper_results/figs/figs_questionnaire/3a_Concentration_Infrared.jpg', dpi=300, bbox_inches='tight')


#3b Concentration Level Webcam Device
labels = ["Yes.", "No.", "Do not Know/Maybe."]
sizes = [10, 80, 10] 
colors = ['#6495ED', '#D2691E', '#B0B0B0'] 
hatches = ['//', '\\\\', '']  

fig, ax = plt.subplots(figsize=(5.5, 3.5))  
wedges, texts, autotexts = ax.pie(sizes, labels=None, autopct='%1.2f%%',
                                  colors=colors, startangle=140, pctdistance=0.8,
                                  wedgeprops={'edgecolor': '#4D4D4D', 'linewidth': 2})
i = 0
for wedge in wedges:
    wedge.set_hatch(hatches[i])
    i += 1

total_size = sum(sizes)
for autotext in autotexts:
    autotext.set_color('#333333')
    autotext.set_fontsize(12)  
    autotext.set_weight('bold')
    autotext.set_bbox(dict(facecolor='white', edgecolor='none', boxstyle='round,pad=0.2'))

# ax.set_title(r'b) \textbf{Concentration level} during experiment due to the use of \textbf{Webcam device}',
#              fontsize=11, color='black', pad=1)
ax.set_title(r'b)', fontsize=20, color='black', pad=1, loc='left')

ax.legend(labels, loc='upper center', bbox_to_anchor=(0.5, 0), fontsize=11, frameon=True, fancybox=True)
plt.tight_layout(pad=0.1)
plt.savefig('paper_results/figs/figs_questionnaire/3b_Concentration_Webcam.jpg', dpi=300, bbox_inches='tight')




#4a Privacy Threat Infrared Device
labels = ["Yes.", "No.", "Do not Know/Maybe."]
sizes = [20, 50, 30] 
colors = ['#6495ED', '#D2691E', '#B0B0B0'] 
hatches = ['//', '\\\\', '']  

fig, ax = plt.subplots(figsize=(5.5, 3.5))  
wedges, texts, autotexts = ax.pie(sizes, labels=None, autopct='%1.2f%%',
                                  colors=colors, startangle=140, pctdistance=0.8,
                                  wedgeprops={'edgecolor': '#4D4D4D', 'linewidth': 2})
i = 0
for wedge in wedges:
    wedge.set_hatch(hatches[i])
    i += 1

total_size = sum(sizes)
for autotext in autotexts:
    autotext.set_color('#333333')
    autotext.set_fontsize(12)  
    autotext.set_weight('bold')
    autotext.set_bbox(dict(facecolor='white', edgecolor='none', boxstyle='round,pad=0.2'))

# ax.set_title(r'a) \textbf{Potential feeling of privacy threat} in the daily use of \textbf{Infrared device}',
#              fontsize=11, color='black', pad=1) 
ax.set_title(r'a)', fontsize=20, color='black', pad=1, loc='left')

ax.legend(labels, loc='upper center', bbox_to_anchor=(0.5, 0), fontsize=11, frameon=True, fancybox=True)
plt.tight_layout(pad=0.1)
plt.savefig('paper_results/figs/figs_questionnaire/4a_Privacy_Infrared.jpg', dpi=300, bbox_inches='tight')

#4b Privacy Threat Infrared Device
labels = ["Yes.", "No.", "Do not Know/Maybe."]
sizes = [20, 40, 40] 
colors = ['#6495ED', '#D2691E', '#B0B0B0'] 
hatches = ['//', '\\\\', '']  

fig, ax = plt.subplots(figsize=(5.5, 3.5))  
wedges, texts, autotexts = ax.pie(sizes, labels=None, autopct='%1.2f%%',
                                  colors=colors, startangle=140, pctdistance=0.8,
                                  wedgeprops={'edgecolor': '#4D4D4D', 'linewidth': 2})
i = 0
for wedge in wedges:
    wedge.set_hatch(hatches[i])
    i += 1

total_size = sum(sizes)
for autotext in autotexts:
    autotext.set_color('#333333')
    autotext.set_fontsize(12)  
    autotext.set_weight('bold')
    autotext.set_bbox(dict(facecolor='white', edgecolor='none', boxstyle='round,pad=0.2'))

# ax.set_title(r'b) \textbf{Potential feeling of privacy threat} in the daily use of \textbf{Webcam device}',
#              fontsize=11, color='black', pad=1) 

ax.set_title(r'b)', fontsize=20, color='black', pad=1, loc='left')
ax.legend(labels, loc='upper center', bbox_to_anchor=(0.5, 0), fontsize=11, frameon=True, fancybox=True)
plt.tight_layout(pad=0.1)
plt.savefig('paper_results/figs/figs_questionnaire/4b_Privacy_Webcam.jpg', dpi=300, bbox_inches='tight')


#5 Intrusiveness Sense after Experiment
labels = ["Infrared Device was perceived as more intrusive.", "Webcam Device was perceived as more intrusive.", "Both were perceived equally intrusive.", "Neither were perceived intrusive."]
sizes = [40, 30, 20, 10] 
sizes = [40, 30, 20, 10] 
colors = ['#6495ED', '#D2691E', '#B0B0B0', '#32CD32'] 
hatches = ['//', '\\\\', '..', 'xx']

fig, ax = plt.subplots(figsize=(5.5, 3.5))  
wedges, texts, autotexts = ax.pie(sizes, labels=None, autopct='%1.2f%%',
                                  colors=colors, startangle=140, pctdistance=0.8,
                                  wedgeprops={'edgecolor': '#4D4D4D', 'linewidth': 2})
i = 0
for wedge in wedges:
    wedge.set_hatch(hatches[i])
    i += 1

total_size = sum(sizes)
for autotext in autotexts:
    autotext.set_color('#333333')
    autotext.set_fontsize(12)  
    autotext.set_weight('bold')
    autotext.set_bbox(dict(facecolor='white', edgecolor='none', boxstyle='round,pad=0.2'))

# ax.set_title(r'\textbf{Intrusiveness sense} after experiment',
#              fontsize=11, color='black', pad=1) 

ax.legend(labels, loc='upper center', bbox_to_anchor=(0.5, 0), fontsize=12, frameon=True, fancybox=True)
plt.tight_layout(pad=0.1)
plt.savefig('paper_results/figs/figs_questionnaire/5_Intrusiveness_Sense.jpg', dpi=300, bbox_inches='tight')


#6a Symtoms Infrared Device

labels = ["No symptoms reported", "Tearing", "Burning Eyes", "Dryness", "Irritation", "Tiredness of eyes"]
sizes = [3, 1, 1, 1, 3, 2]
colors = ['#B0B0B0', '#555555', '#555555', '#555555', '#555555', '#555555']
hatches = ['//', '', '', '', '', '', '']

fig, ax = plt.subplots(figsize=(7, 3.5))
y_pos = np.arange(len(labels))

bars = ax.barh(y_pos, sizes, color=colors, edgecolor='#4D4D4D', linewidth=2)

# Apply hatches
for bar, hatch in zip(bars, hatches):
    bar.set_hatch(hatch)

ax.set_yticks(y_pos)
ax.set_yticklabels(labels)
ax.set_xlabel("Number of Participants", fontsize=16)
ax.set_xlim(0, 10)
ax.set_xticks(np.arange(0, 11, 1))
ax.set_title(r'a) Symptoms after experiment with \textbf{Infrared device}', fontsize=16, pad=8)
# ax.set_title(r'a)', fontsize=20, color='black', pad=1, loc='left')

plt.tight_layout(pad=0.5)
plt.savefig('paper_results/figs/figs_questionnaire/6a_symptoms_infrared.jpg', dpi=300, bbox_inches='tight')

#6b Symtoms Webcam Device

labels = ["No symptoms reported", "Tearing", "Burning Eyes", "Dryness", "Irritation", "Tiredness of eyes"]
sizes = [7, 0, 0, 2, 0, 1]
colors = ['#B0B0B0', '#555555', '#555555', '#555555', '#555555', '#555555']
hatches = ['//', '', '', '', '', '', '']

fig, ax = plt.subplots(figsize=(7, 3.5))
y_pos = np.arange(len(labels))

bars = ax.barh(y_pos, sizes, color=colors, edgecolor='#4D4D4D', linewidth=2)

# Apply hatches
for bar, hatch in zip(bars, hatches):
    bar.set_hatch(hatch)

ax.set_yticks(y_pos)
ax.set_yticklabels(labels)
ax.set_xlabel("Number of Participants", fontsize=16)
ax.set_xlim(0, 10)
ax.set_xticks(np.arange(0, 11, 1))
ax.set_title(r'b) Symptoms after experiment with \textbf{Webcam device}', fontsize=16, pad=8)
plt.tight_layout(pad=0.5)
plt.savefig('paper_results/figs/figs_questionnaire/6b_symptoms_webcam.jpg', dpi=300, bbox_inches='tight')
