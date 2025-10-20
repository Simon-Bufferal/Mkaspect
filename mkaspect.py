    #!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ========================================================================= #
# Executable mkaspect - version 11.5 - 25/08/24 - Python 3.13.5             #
# CONTACT: Simon Bufféral - simon.bufferal@ens.fr                           #
# -> Calculates needed parameters then runs ASPECT and deals with output    #
# Requirements : DIR/sources    = list of models to run                     #
#                DIR/trame.prm  = model for PRM file                        #
# - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - #
# Usage : $ mkaspect.py []      Overwrites .PRM file(s)                     #
#                       [-k]    Keep (do NOT overwrite) .PRM file(s)        #
#                       [-r]    Runs .PRM files                             #
#                       [-t N]  Waits N hour[s] to start                    #
#                       [-s file]    Renames file.PVD and round steps to Ma #
# ========================================================================= #

################################
################################ VARS
################################

from os import getlogin, _exit, makedirs, remove, rename, chdir, listdir
from os.path import isdir
from shutil import rmtree, copyfile

user = getlogin()

# if user == 'simon' :
#     DIR = '/Users/simon/Dropbox/Simon/Documents/Travaux/Grèce/Péloponnèse/Aspect_pelop/'
#     OUT = f'{DIR}2D/'
if user == 'simon' :
    DIR = '/home/simon/Aspect/'
    OUT = '/share/Aspect/'
elif user == 'bufferals' :
    DIR = '/storage/simple/projects/geodyn/Aspect_SB/Param/'
    OUT = '/lustre/bufferals/2D'
elif user == 'etudiants' : 
    DIR = '/Users/etudiants/Aspect_SB/'
    OUT = f'{DIR}2D/'
else : 
    print("I don't know you.")
    _exit(0)

DEFAULT = "CODE 12 2 6 .85 48-14-2 7 .1 18 350 4 4 23 23 120 014 050 150 .6 0 1 3 2 293 040 200 1 1.5 2.7 2.9  1e-25 8e-28 4.7 4.0 297 223 45. 45. .5 .33"

################################
# List of lines to modify

INDEXES = [ 'set Output directory',
            'set End time',
            '    set X repetitions',
            '    set Y repetitions',
            '    set X extent',
            '    set Y extent',
            '      set Function expression = 0',
            '  set Initial adaptive refinement',
            '  set Refinement fraction',
            '    set Function expression              = if( y>=40e3',
            '    set Function expression              = if( x<50e3',
            '    set Function expression = if( x<100e3',
            '    set Function expression = 0; ',
            '    set Top temperature',
            '    set Function expression = -40e-3',
            '    set Function expression = if( (h-y)<=20.e3',
            '    set Compositional heating values',
            '    set Thermal diffusivities',
            '    set Heat capacities',
            '    set Densities',
            '    set Thermal expansivities',
            '    set Prefactors for dislocation creep',
            '    set Stress exponents for dislocation creep',
            '    set Activation energies for dislocation creep',
            '    set Activation volumes for dislocation creep',
            '    set Angles of internal friction',
            '    set Cohesions',
            '    set Cohesion strain weakening factors',
            '    set Friction strain weakening factors',
            '    set Time between graphical output',
             ]

################################
################################ TOOLS
################################

def mkdir (path2dir, crush=False) :
    ''' Makes directory '''
    if not isdir(path2dir):
        makedirs(path2dir)
    elif crush :
        # Removes directory if existing
        rmtree(path2dir)
        makedirs(path2dir)
    return

################################
################################ MAIN
################################

def read_sources (path) :
    '''
    Reads personnal "DIR"/sources file
    Returns list of params for each uncommented model
    '''
    with open(f'{DIR}sources') as file :
        params = []
        n = len(file.readline().split())
        for line in file :
            if not line.startswith('#') :
                var = line.split()
                if len(var) == n :
                    params += [var]
    return params

################################

def read_trame (path) :
    '''
    Reads default aspect parameter file "DIR"/trame.prm
    '''
    with open (f'{DIR}trame.prm') as file :
        lines = file.readlines()
    return lines

################################

def draw_model (model, message, path) :
    '''
    Saves model cartoon in "DIR"/models
    Overwrites if necessary
    '''
    with open (f'{DIR}models') as file :
        lines = file.readlines()
    for i, line in enumerate(lines) :
        if f'{model} ' in line :
            break
    if i < len(lines)-1 :
        for k in range(15) :
            del lines[i-2]
    with open (f'{DIR}models', 'w') as file :
        for line in lines :
            file.write(line)
        file.write('\n')
        file.write(message)
    return 

################################

def calc_params (model, default) :
    '''
    Returns parameters as requested in a ASPECT .prm file
    Draws model outline on STDOUT and in "DIR"/models 
    '''
    default = default.split()

    for i, param in enumerate(model) : 
        if param[-1] == '-' :
            model[i] = default[i]

    (NAME, NP, Ri, Rf, Fr, hRf, tf, dt, grad, wid, ix, iy, h1, h2, 
     h3, hst, hsw, hsp, v1, v2, vst, vsw, vsh, Ts, Tst, Tsw, A1, A2,
     d1, d2, p_cr_1, p_cr_2, cr1, cr2, Ac1, Ac2, ph1, ph2, wC, wPh) = model

    root = NAME
    for i in range(10) :
        root = root.split(str(i))[0]
    path = f'_{root}/{NAME}'
    hrefin = hRf.split('-')
    dT = float(grad)
    # hseed = float(hs)
    h1, h2, h3 = [float(h) for h in [h1, h2, h3]]
    k1, k2, k3 = 2.5, 2.5, 3.3
    Ts = float(Ts)
    Tn = round(Ts + h1*dT, 1)
    Tm = round(Tn + h2*dT*k1/k2, 1)
    Tb = round(Tm + h3*dT*k1/k3, 1)
    if Tb > 1450 :
        h3 = int((1450 - Tm)*k3/dT/k1)
        Tb = round(Tm + h3*dT*k1/k3, 1)
    H = h1 + h2 + h3
    xstep = float(hsp)
    hstep = float(hst)
    hsw = float(hsw)
    vst = float(vst)
    vsw = float(vsw)
    vsh = float(vsh)
    Tst = float(Tst)
    Tsw = float(Tsw)
    
    ht = H*1e3
    wid = int(wid)
    Nx = str(int(float(wid)/(2*float(ix))))
    Ny = str(int(float(H)/(2*float(iy))))
    v = float(v1) + float(v2)

##########
# Variable Refinement : 

    if len(hrefin) == 3 :
        refmin = f'if( t<1e6, if( x<=250e3 && y>={H-float(hrefin[0])}e3, 1, 0), if( x>=90e3, if( x<=250e3, if( y>={H-float(hrefin[0])}e3, if( x>200e3, 1, if( y>={H-float(hrefin[1])}e3, if( y>={H-float(hrefin[2])}e3, 3, 2), 1)), 0), 0), 0))'
    elif len(hrefin) == 2 :
        refmin = f'if( t<1e4, 1, if( x>=90e3, if( x<=250e3, if( y>={H-float(hrefin[0])}e3, if( x>200e3, 1, if( y>={H-float(hrefin[1])}e3, 2, 1)), 0), 0), 0))'
    elif len(hrefin) == 1 and hrefin[0] != '0' :
        refmin = f'if( t<1e4, 1, if( x>=90e3, if( x<=250e3, if( y>={H-float(hrefin[0])}e3, 1, 0), 0), 0))'
    else :
        refmin = '0'

    refmax = f'if( t<1e4, 1, if( x<90e3, 1, if( x>250e3, 0, if( x>220e3, 1, if( y<{h3+10}e3, 1, if( y<{H-16}e3, 2, if( y<{H-14}e3, 3, {max(3, int(Rf))})))))))'

##########
# Variable velocity
    if vst != 0 :
  # Cosine step of vst amplitude (%), vsw half-wavelength and centered vsh km above the Moho
  # VST NOT YET IMPLEMENTED!
        V = (' ').join(f'''
            if( x>=({float(wid)/2}e3),
                min(t*1e-6, 1)*{v2}*cm/year,
                if( y>={h3+vsh+vsw/2}e3,
                    min(t*1e-6, 1)*-{v1}*cm/year, 
                    if( y>={h3+vsh-vsw/2}e3, 
                        (1*cm/year)*min(t*1e-6, 1)*({v1}*(cos(2*pi*(y-{h3+vsh-vsw/2}e3)/{2*vsw}e3) - 1)/2), 
                        0*cm/year))) ;
            if( x >= 50e3, ({v*(h1+h2-vsh)/(wid/2-25):.5e}*cm/year)*(1-cos(2*pi*(x*1e-3-50)/600))/2, 0)'''.replace('\n', ' ').split())
#           if( x < 300e3, min(t*1e-6, 1)*({v*(h1+h2-vsh)/150:.5e}*cm/year)*(1-cos(2*pi*(x*1e-3)/300))/2, 0)'''.replace('\n', ' ').split())
#           if( x < 150e3, ({v*(h1+h2-vsh)/(wid-75):.5e}*cm/year)*(1-cos(2*pi*(x*1e-3)/300))/2, {v*(h1+h2-vsh)/(wid-75):.5e}*cm/year)'''.replace('\n', ' ').split())
#           if( x >=150e3, ({v*(h1+h2-vsh)/(wid/2-75):.5e}*cm/year)*(1-cos(2*pi*(x*1e-3-150)/300))/2, 0)'''.replace('\n', ' ').split())

        # yL_low = h3 + vsh - vsw/2
        # yR_low = h1 + h2 - vsh - vsw/2

        # V = (' ').join(f'''
        #     if( x >= ({float(wid)/2}e3),
        #         if( y <= {yR_low}e3,
        #             min(t*1e-6, 1)*-{v1}*cm/year,
        #             if( y < {yR_low + vsw}e3,
        #                 (1*cm/year)*min(t*1e-6, 1)*
        #                 (-{v1}*(1 + cos(2*pi*(y - {yR_low}e3)/{2*vsw}e3))/2),
        #                 0*cm/year
        #             )
        #         ),
        #         if( y >= {yL_low + vsw}e3,
        #             min(t*1e-6, 1)*-{v1}*cm/year,
        #             if( y >= {yL_low}e3,
        #                 (1*cm/year)*min(t*1e-6, 1)*
        #                 ({v1}*(cos(2*pi*(y - {yL_low}e3)/{2*vsw}e3) - 1)/2),
        #                 0*cm/year
        #             )
        #         )
        #     )
        #     ;
        #     0*cm/year
        # '''.replace('\n', ' ').split())

    else : 
        V = f'if( x<({float(wid)/2}e3), -{v1}*cm/year, {v2}*cm/year) ; {v*ht*1e-3/wid}*cm/year'

##########
# Variable crust thickness
    # if TYP == 4 :
    #     Z = f'''0 ; 
    #             if( y>={H-h1}e3, 1, 0) ;
    #             if( x>100e3, 
    #                 if( y<{H-h1}e3 && y>=({h3}e3 + 7e3 + 7e3*cos(2*pi*(x+100e3)/({wid}e3-100e3))), 1, 0), 
    #                 if( y<{H-h1}e3 && y>=({h3}e3 + 14e3), 1, 0)) ; 
    #             if( x>100e3, 
    #                 if( y<({h3}e3 + 7e3 + 7e3*cos(2*pi*(x+100e3)/({wid}e3-100e3))) && y>-{H}e3, 1, 0),  
    #                 if( y<({h3}e3 + 14e3) && y>-{H}e3, 1, 0));'''.replace('\n', ' ')

  # Cosine step of hstep amplitude (%), hsw half-wavelength and starting at xstep km from the left
    if hst != 0 :

        dh = int(-hstep*7e2*(3.3 - float(d2))/(3.3 - 1))
        topo = (' ').join(f'''
                if( x>=({xstep}e3) && x<({xstep}e3+{hsw}e3), 
                    {dh}*(1 - cos(2*pi*(x-{xstep}e3)/{hsw*2}e3))/2,
                    if( x>=({xstep}e3+{hsw}e3), {dh}, 0 ))'''.replace('\n', '').split())

        Z = (' ').join(f'''
            0 ; 0 ; 
            if( x>=({xstep}e3) && x<({xstep}e3+{hsw}e3), 
                if( y>={H-h1}e3 + {dh}*(1 - cos(2*pi*(x-{xstep}e3)/{hsw*2}e3))/2, 1, 0),
                if( x>=({xstep}e3+{hsw}e3), 
                    if( y>={H-h1}e3 + {dh}, 1, 0),
                    if( y>={H-h1}e3, 1, 0))) ; 
            if( x>=({xstep}e3) && x<({xstep}e3+{hsw}e3), 
                if( y<{H-h1}e3 + {dh}*(1 - cos(2*pi*(x-{xstep}e3)/{hsw*2}e3))/2 && y>=({h3}e3 + {hstep}*(1e3 - 1e3*cos(2*pi*(x-{xstep}e3)/{hsw*2}e3))/2), 1, 0),
                if( x>=({xstep}e3+{hsw}e3), 
                    if( y<{H-h1}e3 + {dh} && y>={h3}e3 + {hstep}e3, 1, 0),
                    if( y<{H-h1}e3 && y>={h3}e3, 1, 0))) ; 
            if( x>=({xstep}e3) && x<({xstep}e3+{hsw}e3), 
                if( y<({h3}e3 + {hstep}*(1e3 - 1e3*cos(2*pi*(x-{xstep}e3)/{hsw*2}e3))/2), 1, 0),
                if( x>=({xstep}e3+{hsw}e3), 
                    if(y<{h3}e3 + {hstep}e3 && y>-{H}e3, 1, 0),
                    if(y<{h3}e3 && y>-{H}e3, 1, 0))) ;'''.replace('\n', '').split())



  # SEED
    # elif hseed > 0 :
    #     Z = f'''0 ; 
    #             if( y>={H-h1}e3, 1, 0) ;
    #             if( y>={H-h1-hseed}e3, 1, 0) ;
    #             if( x>50e3, 
    #                 if( y<{H-h1-hseed}e3 && y>=({h3}e3 + 7e3 + 7e3*cos(2*pi*(x+100e3)/({wid}e3-100e3))), 1, 0), 
    #                 if( y<{H-h1-hseed}e3 && y>=({h3}e3 + 14e3), 1, 0)) ; 
    #             if( x>50e3, 
    #                 if( y<({h3}e3 + 7e3 + 7e3*cos(2*pi*(x+100e3)/({wid}e3-100e3))) && y>-{H}e3, 1, 0),  
    #                 if( y<({h3}e3 + 14e3) && y>-{H}e3, 1, 0));'''.replace('\n', ' ')


    else : 
        Z = f'0 ; if( y>={H-h1}e3, 1, 0) ; if (x>100e3 && x<({wid}e3-100e3), if( y<{H-h1}e3 && y>=({h3}e3 + ampl*sin(2*pi*x/lambda)), 1, 0), if( y<{H-h1}e3 && y>=({h3}e3), 1, 0)) ; if (x>100e3 && x<({wid}e3-100e3), if(y<({h3}e3 + ampl*sin(2*pi*x/lambda)) && y>-{H}e3, 1, 0),  if(y<({h3}e3) && y>-{H}e3, 1, 0));'
 
    Qs1 = round((Tn - Ts)*k1/(h1*1e3) + (float(A1)*1e-6)*(h1*1e3)/2, 3)
    Qs2 = round((Tm - Tn)*k2/(h2*1e3) + float(A2)*1e-6*(h2*1e3)/2, 3)
    Qs3 = round((Tb - Tm)*k3/(h3*1e3), 3)

##########
# Variable thermal gradient
    # if TYP == 3 :
    #     T = f'''if( x<{wid}-{Tsw}e3,
    #                 if( ({H}e3-y)<={h1}e3, 
    #                     {Ts} + ({Qs1}/{k1})*({H}e3-y) - ({A1}e-6*({H}e3-y)*({H}e3-y))/(2.0*{k1}), 
    #                     if( ({H}e3-y)>{h1}e3 && y>={h3}e3, 
    #                         {Tn} + ({Qs2}/{k2})*({H}e3-y-{h1}e3), 
    #                         min(1600, {Tm} + ({Qs3}/{k3})*({h3}e3-y)))), 
    #                 if( x>({wid}e3-50e3), 
    #                     if( ({H}e3-y)<={h1}e3, 
    #                         {Ts} + 300*({H}e3-y)/({h1}e3+{h2}e3) + ({Qs1}/{k1})*({H}e3-y) - ({A1}e-6*({H}e3-y)*({H}e3-y))/(2.0*{k1}), 
    #                         if( ({H}e3-y)>{h1}e3 && y>={h3}e3, 
    #                             {Tn} + 300*({H}e3-y)/({h1}e3+{h2}e3) + ({Qs2}/{k2})*({H}e3-y-{h1}e3), 
    #                             min(1600, {Tm} + 600*(2*{h3}e3-y)/(2*{h3}e3) + ({Qs3}/{k3})*({h3}e3-y)))), 
    #                     if( ({H}e3-y)<={h1}e3, 
    #                         {Ts} + (x*2e-3-200)*({H}e3-y)/({h1}e3+{h2}e3) + ({Qs1}/{k1})*({H}e3-y) - ({A1}e-6*({H}e3-y)*({H}e3-y))/(2.0*{k1}), 
    #                         if( ({H}e3-y)>{h1}e3 && y>={h3}e3, 
    #                             {Tn} + (x*2e-3-200)*({H}e3-y)/({h1}e3+{h2}e3) + ({Qs2}/{k2})*({H}e3-y-{h1}e3), 
    #                             min(1600, {Tm} + (x*2e-3-200)*2*(2*{h3}e3-y)/(2*{h3}e3) + ({Qs3}/{k3})*({h3}e3-y))))));'''.replace('\n', ' ')
    #     Tb = '1600'
        
    if Tst != 0 :
        T = (' ').join(f'''
            if( x<50e3,
                if( ({H}e3-y)<={h1}e3, 
                    {Ts} + ({Qs1}/{k1})*({H}e3-y) - ({A1}e-6*({H}e3-y)*({H}e3-y))/(2*{k1}), 
                    if( ({H}e3-y)>{h1}e3 && y>={h3}e3, 
                        {Tn} + ({Qs2}/{k2})*({H}e3-y-{h1}e3) - ({A2}e-6*({H}e3-y-{h1}e3)*({H}e3-y-{h1}e3))/(2*{k2}), 
                        {Tm} + ({Qs3}/{k3})*({h3}e3-y))), 
                if( x>({Tsw}e3+50e3), 
                    if( ({H}e3-y)<={h1}e3, 
                        {Ts} + 10*{Tst}*({H}e3-y)/({h1}e3+{h2}e3) + ({Qs1}/{k1})*({H}e3-y) - ({A1}e-6*({H}e3-y)*({H}e3-y))/(2*{k1}), 
                        if( ({H}e3-y)>{h1}e3 && y>={h3}e3, 
                            {Tn} + 10*{Tst}*({H}e3-y)/({h1}e3+{h2}e3) + ({Qs2}/{k2})*({H}e3-y-{h1}e3) - ({A2}e-6*({H}e3-y-{h1}e3)*({H}e3-y-{h1}e3))/(2*{k2}), 
                            {Tm} + 10*{Tst}*(2*{h3}e3-y)/{h3}e3 + ({Qs3}/{k3})*({h3}e3-y))), 
                    if( ({H}e3-y)<={h1}e3, 
                        {Ts} + (x*2e-3-100)*5/{Tsw}*{Tst}*({H}e3-y)/({h1}e3+{h2}e3) + ({Qs1}/{k1})*({H}e3-y) - ({A1}e-6*({H}e3-y)*({H}e3-y))/(2*{k1}), 
                        if( ({H}e3-y)>{h1}e3 && y>={h3}e3, 
                            {Tn} + (x*2e-3-100)*5/{Tsw}*{Tst}*({H}e3-y)/({h1}e3+{h2}e3) + ({Qs2}/{k2})*({H}e3-y-{h1}e3) - ({A2}e-6*({H}e3-y-{h1}e3)*({H}e3-y-{h1}e3))/(2*{k2}), 
                            {Tm} + (x*2e-3-100)*5/{Tsw}*{Tst}*(2*{h3}e3-y)/{h3}e3 + ({Qs3}/{k3})*({h3}e3-y)))));'''.replace('\n', ' ').split())
#                               min(1600, {Tm} + (x*2e-3-100)*5/{Tsw}*{Tst}*(2*{h3}e3-y)/{h3}e3 + ({Qs3}/{k3})*({h3}e3-y))))));'''.replace('\n', ' ')
    else :     
        T = f'if( ({H}e3-y)<={h1}e3, {Ts} + ({Qs1}/{k1})*({H}e3-y) - ({A1}e-6*({H}e3-y)*({H}e3-y))/(2.0*{k1}), if( ({H}e3-y)>{h1}e3 && y>={h3}e3, {Tn} + ({Qs2}/{k2})*({H}e3-y-{h1}e3), min(1600, {Tm} + ({Qs3}/{k3})*({h3}e3-y))));'
    
    qs3 = int(Qs3*1e3)

###########
# Heat flux

    # Heat flux with step of Tsw km width starting at 50 km
    if Tst != 0 : 
        Qs3 = (' ').join(f'''
             if( x<50e3, 
                -{Qs3} + 0.01, 
                if( x>({Tsw}e3+50e3), 
                    -{Qs3} + 0.01 - 2*{Tsw}e3*{round(150/Tsw, 2)}*{round(Tst/30, 2)}*1e-7, 
                    -{Qs3} + 0.01 - 2*(x-50e3)*{round(150/Tsw, 2)}*{round(Tst/30, 2)}*1e-7))'''.replace('\n', ' ').split())

    # Linear increase of heat flux
    # elif TYP == 7 or TYP == 9 :
    #     Qs3 = f'-{Qs3} + 10e-3 - x*1e-7'

    else :
        Qs3 = f'-{Qs3}'

        #       | Input | Strain |  Upper |  Lower | Mantle |
    A        = f'   0   ,  0 , 0 , {A1}e-6, {A2}e-6,    0   '
    Lambda   = f'1.33e-6,  0 , 0 , 1.15e-6, 1.33e-6, 1.33e-6'
    Cp       = f'  750  ,  0 , 0 ,   800  ,   750  ,   750  '
    D        = f' 3.3e3 ,  0 , 0 ,  {d1}e3,  {d2}e3,  3.3e3 '
    Alpha    = f'  4e-6 ,  0 , 0 ,   4e-6 ,   4e-6 ,  4e-6  '
    pr_Creep = f' 6e-16 ,  1 , 1 ,{p_cr_1},{p_cr_2},  6e-16 '
    Creep    = f'   4   ,  1 , 1 ,  {cr1} ,  {cr2} ,    4   '
    AcE      = f' 530e3 ,  0 , 0 , {Ac1}e3, {Ac2}e3,  530e3 '
    AcV      = f' 18.e-6,  0 , 0 , 10.e-6 , 10.e-6 , 18.e-6 '
    Phi      = f'   30  ,  0 , 0 ,  {ph1} ,  {ph2} ,    30  '
    C0       = f'  20e6 ,  0 , 0 ,   20e6 ,   20e6 ,   20e6 '

    v    = "{:.2f}".format(v)
    h    = '{:3d}'.format(int(h3))
    name = "{:^15s}".format(f'MODEL {NAME}')

    message = f'''
    ########################################
    #########    {name}    ########
    #                                      #
    #   {v} cm/an             ({tf.zfill(2)} Ma)     #
    # <-------------- {int(Ts)-273}°C ------------    #
    #    | {int(h1)} km              nappes  |    #
    #    ----------- {int(Tn)-273}°C ------------    #
    #    | {int(h2)} km           {str(int(h2-hstep)).rjust(2)} km      |    #
    #    ----------  {int(Tm)-273}°C -------MOHO-    #
    #    |{h} km                      |    #
    #    ---------| { qs3 } mW/m |----------    #
    #                     <--{wid} km-->     #
    #                                      #
    ########################################'''

    print(message)

    return (NAME, path, f'{tf}e6', Nx, Ny, f'{wid}e3', f'{int(H)}e3', topo, Ri, Fr, refmin, refmax, V, Z, str(Ts), 
            str(Qs3), T, A, Lambda, Cp, D, Alpha, pr_Creep, Creep, AcE, AcV, Phi, C0, wC, wPh, f'{dt}e6', message)

################################

def write_params (params, lines, indexes, path, default) :
    '''
    Creates a new directory to run ASPECT model
    Writes requested parameters into a ASPECT .prm file
    '''
    for model in params :
        # Lists parameters
        expressions = calc_params(model, default)
        name = expressions[0]
        fold = expressions[1]

        message = expressions[-1]
        draw_model (name, message, path)

        expressions = expressions[1:-1]
        n = len(expressions)

        # Fresh start
        mkdir(f'{path}{fold}', crush=True)

        with open (f'{path}{fold}/{name}.prm', 'w') as outfile :
            k = 0
            for line in lines : 

                if k < n and line.startswith(indexes[k]) :
                    index = line.split('=')[0]
                    outfile.write(f'{index}= {expressions[k]}\n')
                    k += 1
                    
                else :
                    outfile.write(line)
    return

################################

def wait (args) :
    t = 0
    for arg in args :
        try :
            t = float(arg)
        except :
            pass
    if t > 0 :
        from time import sleep
        while t >=2 :
            stdout.write(f'\033[KWaiting {int(round(t,0))} hours...\r')
            sleep(3600)
            t -= 1
        mn = t*60
        while mn >= 2 :
            stdout.write(f'\033[KWaiting {int(mn)} minutes...\r')
            sleep(60)
            mn -= 1
        stdout.write(f'\033[KWaiting 1 minute...\r')
        sleep(60)
        stdout.write(f'\033[K                    \r')
    return

################################

def round_steps (path, to_file, crush=True) :
    '''
    Rounds the timesteps
    '''
    with open (f'{path}/{to_file}.pvd', 'w') as file :
        with open (f'{path}/solution.pvd', 'r') as from_file:
            for line in from_file :
                if 'timestep' in line : 
                    spl1 = line.split('timestep="')
                    spl2 = spl1[1].split('" group=')
                    file.write(f'{spl1[0]}timestep="{round(float(spl2[0])/1e6, 1)}" group={spl2[1]}')
                else :
                    file.write(line)
    if crush : 
        remove(f'{path}/solution.pvd')
    return

################################

def re_round_steps (file) :
    '''
    Rounds the timesteps
    '''
    file = file.replace('.pvd ','.pvd')
    path = ('/').join(file.split('/')[:-1])
    rename(file, f'{path}/solution.pvd')
    round_steps(path, file.split('/')[-2:-1][0])
    return

################################
################################ EXEC
################################

if __name__ == '__main__' :

    from subprocess import check_output, CalledProcessError, STDOUT
    from sys import argv, stdout

################################ Round steps

    if '-s' in argv :
        for arg in argv[1:] :
            if len(arg) > 5 :
                re_round_steps(arg)

################################

    else :

        #Always start from "DIR"
        chdir(DIR)

    ############################ Set params

        # Reads default model
        lines = read_trame(DIR)

        # Reads requested sources
        params = read_sources(DIR)
        

    ############################ 
    # If not explicitely asked to keep, overwrites program file

        if '-k' not in argv:
            # Creates 1 folder per model with 1 .PRM file
            write_params(params, lines, INDEXES, OUT, DEFAULT)

################################ Run aspect

    # if "$ mkaspect -r"
    if '-r' in argv or '-t' in argv :
        # Run ASPECT

        from time import perf_counter
    
        # For each model
        for model in params : 

            # Path to output
            name = model[0]
            root = name
            for i in range(10) :
                root = root.split(str(i))[0]
            fold = f'_{root}/{name}'

            n_proc = model[1]

            print(f'\n>> Running {name}...')

            # if "$ mkaspect -t N"
            if '-t' in argv :
                # Waits N hours
                wait(argv)

            # Starts count
            start = perf_counter()

    ############################ On computer
    
            # if user == 'simon' :

            #     try :
            #         # Runs Aspect
            #         output = check_output(f'''
            #             /Applications/deal.II.app/Contents/MacOS/dealii-terminal <<EOF
            #             mpirun -np {n_proc} ~/Dropbox/sbin/aspect/build_deal.ii.app/aspect {fold}/{name}.prm >/dev/null
            #             EOF''', shell=True, stderr=STDOUT)

            #     except CalledProcessError as err :
            #         # Catches exceptions
            #         with open(f'{fold}/log.txt', 'a') as file :

            #             file.write(f'\n{"#"*74}\n\n{err.output.decode()}')
            #         print("Ça a planté")

    ############################ On moreee
    
            if user == 'simon' :

                chdir(OUT)
                
                print(f'''mpirun -np {n_proc} aspect {fold}/{name}.prm >/dev/null''')

                check_output(f'echo {fold} > {DIR}last', shell=True)

                try :
                    # Runs Aspect
                    output = check_output(f'''mpirun -np {n_proc} aspect {fold}/{name}.prm >/dev/null''', shell=True, stderr=STDOUT)

                except CalledProcessError as err :
                    # Catches exceptions
                    with open(f'{fold}/log.txt', 'a') as file :

                        file.write(f'\n{"#"*74}\n\n{err.output.decode()}')
                    print("Ça a planté")

                    
    ############################ On la bête

            elif user == 'etudiants' :
                
                chdir(OUT)
                
                print(f'''mpirun -np {n_proc}  /Users/fred/aspect/build/aspect  {fold}/{name}.prm >/dev/null''')

                try :
                    # Runs Aspect
                    output = check_output(f'''mpirun -np {n_proc}  /Users/fred/aspect/build/aspect  {fold}/{name}.prm >/dev/null''', shell=True, stderr=STDOUT)

                except CalledProcessError as err :
                    # Catches exceptions
                    with open(f'{fold}/log.txt', 'a') as file :

                        file.write(f'\n{"#"*74}\n\n{err.output.decode()}')
                    print("Ça a planté")
        

    ############################ On cluster

            elif user == 'bufferals' :

            # Copy model to TO_RUN
            
                WORK = '/storage/simple/projects/geodyn/Aspect_SB/to_run/'

                rmtree(f'{WORK}{fold}')
                check_output(f'cp -r {OUT}britt02 {WORK}to_run/{name}', shell=True)


            # Launches MKSBATCH

                check_output(f'{WORK}sbin/mksbatch', shell=True)
                
                rmtree(f'{WORK}to_run/{name}')
                
                
            # Deals with output
            
                # from time import sleep
            
                # check_output('killall screen 2>/dev/null; auto_autopng 19', shell=True)

                # OUT = []
                # print(' | Waiting for ASPECT to finish...')
                # while len(OUT) == 0 : 
                #     check_output('autopng OneLooP', shell=True)
                #     OUT = [file for file in listdir(DIR) if '.out' in file]

                # rename(f'{DIR}{OUT[-1]}', f'{WORK}to_run/{name}/log.txt')

                # mkdir(f'{WORK}to_run/{name}/binaries')
                # mkdir(f'{WORK}to_run/{name}/solution/')
                # print(' | Waiting for AUTOPNG to convert VTU to PNG...')
                # while len([file for file in listdir(f'{WORK}to_run/{name}/binaries') if '.pvtu' in file]) > len([file for file in listdir(f'{WORK}solution/') if 'T.' in file]) :
                #     check_output('autopng OneLooP', shell=True)

                # rename(f'{WORK}to_run/{name}', f'{DIR}{fold}')

                # check_output(f'killall screen 2>/dev/null; auto_autopng 19 gif', shell=True)

                # mkdir(f'{WORK}solution')
                # print(' | Waiting for AUTOPNG to convert PNG to GIF...')
                # while len([file for file in listdir(f'{WORK}solution') if '.png' in file]) > 0 : 
                #     check_output('autopng OneLooP gif', shell=True)

                # while len([file for file in listdir(f'{WORK}solution') if '.gif' in file]) < len(set([file.split('.')[0] for file in listdir(f'{WORK}solution/tmp') if '.png' in file])) :

                #     sleep(1)

                # if len([file for file in listdir(f'{WORK}solution') if '.gif' in file]) > 0 :

                #     error = True
                #     while error : 
                #         try : 
                #             check_output(f'tar czvf {DIR}solution.tar.gz -C {WORK}solution .', shell=True)
                #             error = False
                #         except :
                #             sleep(1)

                #     rmtree(f'{WORK}solution/tmp')
                #     check_output(f'tar czvf {DIR}solution.tar.gz -C {WORK}solution .', shell=True)
                #     check_output(f'go2gnss -put {DIR}solution.tar.gz aspect', shell=True)
                #     check_output(f'mv {WORK}solution/*.gif {DIR}{fold}', shell=True)
                #     remove(f'{DIR}solution.tar.gz')

                # rmtree(f'{WORK}solution')

    ############################ 

            # Stops count
            stop = int(round((perf_counter() - start)/60, 0))
            print(f' | Task took {stop} mn.')

            check_output(f'rm -f {DIR}last', shell=True)

            try :
                # Renames solution.pvd and rounds steps do 0.1 Ma
                round_steps(fold, name)
            except :
                print(f'Did not even start. No output produced.')

################################
################################ END
################################
