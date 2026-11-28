v {xschem version=3.4.4 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {Per-column 5V-oxide VEXT switch (nvx)} -260 -190 0 0 0.5 0.5 {}
C {devices/ipin.sym} -200 -80 0 0 {name=p1 lab=g}
C {devices/iopin.sym} -200 -40 0 0 {name=p2 lab=a}
C {devices/iopin.sym} -200 0 0 0 {name=p3 lab=b}
C {devices/iopin.sym} -200 40 0 0 {name=p4 lab=vn}
C {sky130_fd_pr/nfet_g5v0d10v5.sym} 100 100 0 0 {name=Mn L=0.5 W=4 nf=1 mult=1 model=nfet_g5v0d10v5 spiceprefix=X ad="'int((nf+1)/2) * W/nf * 0.29'" pd="'2*int((nf+1)/2) * (W/nf + 0.29)'" as="'int((nf+2)/2) * W/nf * 0.29'" ps="'2*int((nf+2)/2) * (W/nf + 0.29)'" nrd=0 nrs=0 sa=0 sb=0 sd=0}
N 120 70 120 50 {}
C {devices/lab_pin.sym} 120 50 1 0 {name=l5 sig_type=std_logic lab=a}
N 120 130 120 150 {}
C {devices/lab_pin.sym} 120 150 3 0 {name=l6 sig_type=std_logic lab=b}
N 80 100 40 100 {}
C {devices/lab_pin.sym} 40 100 0 0 {name=l7 sig_type=std_logic lab=g}
N 120 100 180 100 {}
C {devices/lab_pin.sym} 180 100 0 1 {name=l8 sig_type=std_logic lab=vn}
