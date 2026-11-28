v {xschem version=3.4.4 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {Switched MIM capacitor branch (sample_cap_4, 4 x 5x5 um)} -260 -190 0 0 0.5 0.5 {}
C {devices/ipin.sym} -200 -80 0 0 {name=p1 lab=src}
C {devices/ipin.sym} -200 -40 0 0 {name=p2 lab=sam}
C {devices/ipin.sym} -200 0 0 0 {name=p3 lab=samb}
C {devices/ipin.sym} -200 40 0 0 {name=p4 lab=shr}
C {devices/ipin.sym} -200 80 0 0 {name=p5 lab=shrb}
C {devices/iopin.sym} -200 120 0 0 {name=p6 lab=bus}
C {devices/iopin.sym} -200 160 0 0 {name=p7 lab=vp}
C {devices/iopin.sym} -200 200 0 0 {name=p8 lab=vn}
C {sky130_fd_pr/nfet_01v8.sym} 100 100 0 1 {name=Msamn L=0.5 W=0.55 nf=1 mult=1 model=nfet_01v8 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
C {sky130_fd_pr/pfet_01v8.sym} 340 100 0 0 {name=Msamp L=0.5 W=1 nf=1 mult=1 model=pfet_01v8 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
N 80 70 80 40 {}
N 80 40 360 40 {}
N 360 40 360 70 {}
N 80 130 80 160 {}
N 80 160 360 160 {}
N 360 160 360 130 {}
N 220 40 220 20 {}
C {devices/lab_pin.sym} 220 20 1 0 {name=l9 sig_type=std_logic lab=src}
N 220 160 220 180 {}
C {devices/lab_pin.sym} 220 180 3 0 {name=l10 sig_type=std_logic lab=plate}
N 120 100 140 100 {}
C {devices/lab_pin.sym} 140 100 0 1 {name=l11 sig_type=std_logic lab=sam}
N 320 100 300 100 {}
C {devices/lab_pin.sym} 300 100 0 0 {name=l12 sig_type=std_logic lab=samb}
N 80 100 20 100 {}
C {devices/lab_pin.sym} 20 100 0 0 {name=l13 sig_type=std_logic lab=vn}
N 360 100 420 100 {}
C {devices/lab_pin.sym} 420 100 0 1 {name=l14 sig_type=std_logic lab=vp}
C {sky130_fd_pr/nfet_01v8_lvt.sym} 520 100 0 1 {name=Mshrn L=0.5 W=0.55 nf=1 mult=1 model=nfet_01v8_lvt spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
C {sky130_fd_pr/pfet_01v8_lvt.sym} 760 100 0 0 {name=Mshrp L=0.5 W=1 nf=1 mult=1 model=pfet_01v8_lvt spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
N 500 70 500 40 {}
N 500 40 780 40 {}
N 780 40 780 70 {}
N 500 130 500 160 {}
N 500 160 780 160 {}
N 780 160 780 130 {}
N 640 40 640 20 {}
C {devices/lab_pin.sym} 640 20 1 0 {name=l15 sig_type=std_logic lab=plate}
N 640 160 640 180 {}
C {devices/lab_pin.sym} 640 180 3 0 {name=l16 sig_type=std_logic lab=bus}
N 540 100 560 100 {}
C {devices/lab_pin.sym} 560 100 0 1 {name=l17 sig_type=std_logic lab=shr}
N 740 100 720 100 {}
C {devices/lab_pin.sym} 720 100 0 0 {name=l18 sig_type=std_logic lab=shrb}
N 500 100 440 100 {}
C {devices/lab_pin.sym} 440 100 0 0 {name=l19 sig_type=std_logic lab=vn}
N 780 100 840 100 {}
C {devices/lab_pin.sym} 840 100 0 1 {name=l20 sig_type=std_logic lab=vp}
C {sky130_fd_pr/cap_mim_m3_1.sym} 940 100 0 0 {name=Cunit model=cap_mim_m3_1 W=5 L=5 MF=4 spiceprefix=X}
N 940 70 940 50 {}
C {devices/lab_pin.sym} 940 50 1 0 {name=l21 sig_type=std_logic lab=plate}
N 940 130 940 150 {}
C {devices/lab_pin.sym} 940 150 3 0 {name=l22 sig_type=std_logic lab=vn}
