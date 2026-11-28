v {xschem version=3.4.4 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {Weight latch + AND2 (weight_and)} -260 -190 0 0 0.5 0.5 {}
C {devices/ipin.sym} -200 -80 0 0 {name=p1 lab=d}
C {devices/ipin.sym} -200 -40 0 0 {name=p2 lab=wr}
C {devices/ipin.sym} -200 0 0 0 {name=p3 lab=wrb}
C {devices/ipin.sym} -200 40 0 0 {name=p4 lab=x}
C {devices/opin.sym} -200 80 0 0 {name=p5 lab=q}
C {devices/opin.sym} -200 120 0 0 {name=p6 lab=prod}
C {devices/iopin.sym} -200 160 0 0 {name=p7 lab=vp}
C {devices/iopin.sym} -200 200 0 0 {name=p8 lab=vn}
C {sky130_fd_pr/nfet_01v8.sym} 100 100 0 1 {name=Mwrn L=0.5 W=0.55 nf=1 mult=1 model=nfet_01v8 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
C {sky130_fd_pr/pfet_01v8.sym} 340 100 0 0 {name=Mwrp L=0.5 W=1 nf=1 mult=1 model=pfet_01v8 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
N 80 70 80 40 {}
N 80 40 360 40 {}
N 360 40 360 70 {}
N 80 130 80 160 {}
N 80 160 360 160 {}
N 360 160 360 130 {}
N 220 40 220 20 {}
C {devices/lab_pin.sym} 220 20 1 0 {name=l9 sig_type=std_logic lab=d}
N 220 160 220 180 {}
C {devices/lab_pin.sym} 220 180 3 0 {name=l10 sig_type=std_logic lab=hold}
N 120 100 140 100 {}
C {devices/lab_pin.sym} 140 100 0 1 {name=l11 sig_type=std_logic lab=wr}
N 320 100 300 100 {}
C {devices/lab_pin.sym} 300 100 0 0 {name=l12 sig_type=std_logic lab=wrb}
N 80 100 20 100 {}
C {devices/lab_pin.sym} 20 100 0 0 {name=l13 sig_type=std_logic lab=vn}
N 360 100 420 100 {}
C {devices/lab_pin.sym} 420 100 0 1 {name=l14 sig_type=std_logic lab=vp}
C {sky130_fd_pr/nfet_01v8.sym} 540 100 0 1 {name=Mfbn L=0.5 W=0.55 nf=1 mult=1 model=nfet_01v8 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
C {sky130_fd_pr/pfet_01v8.sym} 780 100 0 0 {name=Mfbp L=0.5 W=1 nf=1 mult=1 model=pfet_01v8 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
N 520 70 520 40 {}
N 520 40 800 40 {}
N 800 40 800 70 {}
N 520 130 520 160 {}
N 520 160 800 160 {}
N 800 160 800 130 {}
N 660 40 660 20 {}
C {devices/lab_pin.sym} 660 20 1 0 {name=l15 sig_type=std_logic lab=qs}
N 660 160 660 180 {}
C {devices/lab_pin.sym} 660 180 3 0 {name=l16 sig_type=std_logic lab=hold}
N 560 100 580 100 {}
C {devices/lab_pin.sym} 580 100 0 1 {name=l17 sig_type=std_logic lab=wrb}
N 760 100 740 100 {}
C {devices/lab_pin.sym} 740 100 0 0 {name=l18 sig_type=std_logic lab=wr}
N 520 100 460 100 {}
C {devices/lab_pin.sym} 460 100 0 0 {name=l19 sig_type=std_logic lab=vn}
N 800 100 860 100 {}
C {devices/lab_pin.sym} 860 100 0 1 {name=l20 sig_type=std_logic lab=vp}
C {sky130_fd_pr/pfet_01v8.sym} 1000 40 0 0 {name=Ml1p L=0.25 W=2 nf=1 mult=1 model=pfet_01v8 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
C {sky130_fd_pr/nfet_01v8.sym} 1000 160 0 0 {name=Ml1n L=0.25 W=1 nf=1 mult=1 model=nfet_01v8 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
N 1020 70 1020 130 {}
N 980 40 960 40 {}
N 960 40 960 160 {}
N 960 160 980 160 {}
N 960 100 930 100 {}
C {devices/lab_pin.sym} 930 100 0 0 {name=l21 sig_type=std_logic lab=hold}
N 1020 100 1070 100 {}
C {devices/lab_pin.sym} 1070 100 0 1 {name=l22 sig_type=std_logic lab=qb}
N 1020 10 1020 -10 {}
C {devices/lab_pin.sym} 1020 -10 1 0 {name=l23 sig_type=std_logic lab=vp}
N 1020 190 1020 210 {}
C {devices/lab_pin.sym} 1020 210 3 0 {name=l24 sig_type=std_logic lab=vn}
N 1020 40 1080 40 {}
C {devices/lab_pin.sym} 1080 40 0 1 {name=l25 sig_type=std_logic lab=vp}
N 1020 160 1080 160 {}
C {devices/lab_pin.sym} 1080 160 0 1 {name=l26 sig_type=std_logic lab=vn}
C {sky130_fd_pr/pfet_01v8.sym} 1260 40 0 0 {name=Ml2p L=0.25 W=2 nf=1 mult=1 model=pfet_01v8 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
C {sky130_fd_pr/nfet_01v8.sym} 1260 160 0 0 {name=Ml2n L=0.25 W=1 nf=1 mult=1 model=nfet_01v8 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
N 1280 70 1280 130 {}
N 1240 40 1220 40 {}
N 1220 40 1220 160 {}
N 1220 160 1240 160 {}
N 1220 100 1190 100 {}
C {devices/lab_pin.sym} 1190 100 0 0 {name=l27 sig_type=std_logic lab=qb}
N 1280 100 1330 100 {}
C {devices/lab_pin.sym} 1330 100 0 1 {name=l28 sig_type=std_logic lab=qs}
N 1280 10 1280 -10 {}
C {devices/lab_pin.sym} 1280 -10 1 0 {name=l29 sig_type=std_logic lab=vp}
N 1280 190 1280 210 {}
C {devices/lab_pin.sym} 1280 210 3 0 {name=l30 sig_type=std_logic lab=vn}
N 1280 40 1340 40 {}
C {devices/lab_pin.sym} 1340 40 0 1 {name=l31 sig_type=std_logic lab=vp}
N 1280 160 1340 160 {}
C {devices/lab_pin.sym} 1340 160 0 1 {name=l32 sig_type=std_logic lab=vn}
C {sky130_fd_pr/pfet_01v8.sym} 1520 40 0 0 {name=Mr1p L=0.25 W=2 nf=1 mult=1 model=pfet_01v8 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
C {sky130_fd_pr/nfet_01v8.sym} 1520 160 0 0 {name=Mr1n L=0.25 W=1 nf=1 mult=1 model=nfet_01v8 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
N 1540 70 1540 130 {}
N 1500 40 1480 40 {}
N 1480 40 1480 160 {}
N 1480 160 1500 160 {}
N 1480 100 1450 100 {}
C {devices/lab_pin.sym} 1450 100 0 0 {name=l33 sig_type=std_logic lab=qs}
N 1540 100 1590 100 {}
C {devices/lab_pin.sym} 1590 100 0 1 {name=l34 sig_type=std_logic lab=nbuf}
N 1540 10 1540 -10 {}
C {devices/lab_pin.sym} 1540 -10 1 0 {name=l35 sig_type=std_logic lab=vp}
N 1540 190 1540 210 {}
C {devices/lab_pin.sym} 1540 210 3 0 {name=l36 sig_type=std_logic lab=vn}
N 1540 40 1600 40 {}
C {devices/lab_pin.sym} 1600 40 0 1 {name=l37 sig_type=std_logic lab=vp}
N 1540 160 1600 160 {}
C {devices/lab_pin.sym} 1600 160 0 1 {name=l38 sig_type=std_logic lab=vn}
C {sky130_fd_pr/pfet_01v8.sym} 1780 40 0 0 {name=Mr2p L=0.25 W=2 nf=1 mult=1 model=pfet_01v8 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
C {sky130_fd_pr/nfet_01v8.sym} 1780 160 0 0 {name=Mr2n L=0.25 W=1 nf=1 mult=1 model=nfet_01v8 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
N 1800 70 1800 130 {}
N 1760 40 1740 40 {}
N 1740 40 1740 160 {}
N 1740 160 1760 160 {}
N 1740 100 1710 100 {}
C {devices/lab_pin.sym} 1710 100 0 0 {name=l39 sig_type=std_logic lab=nbuf}
N 1800 100 1850 100 {}
C {devices/lab_pin.sym} 1850 100 0 1 {name=l40 sig_type=std_logic lab=q}
N 1800 10 1800 -10 {}
C {devices/lab_pin.sym} 1800 -10 1 0 {name=l41 sig_type=std_logic lab=vp}
N 1800 190 1800 210 {}
C {devices/lab_pin.sym} 1800 210 3 0 {name=l42 sig_type=std_logic lab=vn}
N 1800 40 1860 40 {}
C {devices/lab_pin.sym} 1860 40 0 1 {name=l43 sig_type=std_logic lab=vp}
N 1800 160 1860 160 {}
C {devices/lab_pin.sym} 1860 160 0 1 {name=l44 sig_type=std_logic lab=vn}
C {sky130_fd_pr/pfet_01v8.sym} 100 480 0 0 {name=Mnd_pa L=0.25 W=2 nf=1 mult=1 model=pfet_01v8 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
C {sky130_fd_pr/pfet_01v8.sym} 340 480 0 0 {name=Mnd_pb L=0.25 W=2 nf=1 mult=1 model=pfet_01v8 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
C {sky130_fd_pr/nfet_01v8.sym} 220 630 0 0 {name=Mnd_na L=0.25 W=1 nf=1 mult=1 model=nfet_01v8 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
C {sky130_fd_pr/nfet_01v8.sym} 220 740 0 0 {name=Mnd_nb L=0.25 W=1 nf=1 mult=1 model=nfet_01v8 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
N 120 450 120 420 {}
N 120 420 360 420 {}
N 360 420 360 450 {}
N 240 420 240 400 {}
C {devices/lab_pin.sym} 240 400 1 0 {name=l45 sig_type=std_logic lab=vp}
N 120 510 120 540 {}
N 120 540 240 540 {}
N 240 540 360 540 {}
N 360 540 360 510 {}
N 360 540 480 540 {}
N 240 540 240 600 {}
N 240 660 240 710 {}
N 240 770 240 790 {}
C {devices/lab_pin.sym} 240 790 3 0 {name=l46 sig_type=std_logic lab=vn}
N 80 480 60 480 {}
C {devices/lab_pin.sym} 60 480 0 0 {name=l47 sig_type=std_logic lab=x}
N 320 480 300 480 {}
C {devices/lab_pin.sym} 300 480 0 0 {name=l48 sig_type=std_logic lab=q}
N 200 630 160 630 {}
C {devices/lab_pin.sym} 160 630 0 0 {name=l49 sig_type=std_logic lab=x}
N 200 740 160 740 {}
C {devices/lab_pin.sym} 160 740 0 0 {name=l50 sig_type=std_logic lab=q}
N 120 480 180 480 {}
C {devices/lab_pin.sym} 180 480 0 1 {name=l51 sig_type=std_logic lab=vp}
N 360 480 420 480 {}
C {devices/lab_pin.sym} 420 480 0 1 {name=l52 sig_type=std_logic lab=vp}
N 240 630 300 630 {}
C {devices/lab_pin.sym} 300 630 0 1 {name=l53 sig_type=std_logic lab=vn}
N 240 740 300 740 {}
C {devices/lab_pin.sym} 300 740 0 1 {name=l54 sig_type=std_logic lab=vn}
C {sky130_fd_pr/pfet_01v8.sym} 550 480 0 0 {name=Mandp L=0.25 W=2 nf=1 mult=1 model=pfet_01v8 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
C {sky130_fd_pr/nfet_01v8.sym} 550 600 0 0 {name=Mandn L=0.25 W=1 nf=1 mult=1 model=nfet_01v8 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
N 570 510 570 570 {}
N 530 480 510 480 {}
N 510 480 510 600 {}
N 510 600 530 600 {}
N 510 540 480 540 {}
C {devices/lab_pin.sym} 480 540 0 0 {name=l55 sig_type=std_logic lab=nand}
N 570 540 620 540 {}
C {devices/lab_pin.sym} 620 540 0 1 {name=l56 sig_type=std_logic lab=prod}
N 570 450 570 430 {}
C {devices/lab_pin.sym} 570 430 1 0 {name=l57 sig_type=std_logic lab=vp}
N 570 630 570 650 {}
C {devices/lab_pin.sym} 570 650 3 0 {name=l58 sig_type=std_logic lab=vn}
N 570 480 630 480 {}
C {devices/lab_pin.sym} 630 480 0 1 {name=l59 sig_type=std_logic lab=vp}
N 570 600 630 600 {}
C {devices/lab_pin.sym} 630 600 0 1 {name=l60 sig_type=std_logic lab=vn}
