# %% [markdown]
# Oracle Processor Core Factor Table: https://www.oracle.com/contracts/docs/processor-core-factor-table-070634.pdf
# Last update variant: Jan 28, 2026
# %%
ANY_VALUE = r'.*'

DEFAULT_ORACLE_CORE_FACTOR = 0.5

# Populated with vendor, family, model
ORACLE_CORE_FACTORS = {
    # Sun and Fujitsu UltraSPARC T1 processor (1.0 or 1.2 GHz).
    # Only named servers including: Sun Fire T1000 Server, SPARC Enterprise T1000 Server
    # with 6 or 8-core 1.0 GHz UltraSPARC T1 processor. Sun Fire T2000 Server, SPARC Enterprise T2000 Server with 4, 6, or 8-core 1.0 GHz, or 8 core
    # 1.2 GHz UltraSPARC T1 processor. Sun Netra T2000 1.0 or 1.2 GHz UltraSPARC T1 processor.
    ('sun', 'ultrasparc', 't1'): 0.25,

    # SPARC T3 processor
    ('oracle', 'sparc', 't3'): 0.25,

    # Ampere: Altra/AltraMax and AmpereOne, core factor 0.25

    # All other ARM, core factor 1.0
    ('apple', r'apple m\d', ANY_VALUE): 0.5,

    # Sun and Fujitsu UltraSPARC T1 1.4 GHz.
    # Only named servers including: Sun Fire T2000 Server and SPARC Enterprise T2000 Server, with 8-core,
    # 1.4 GHz UltraSPARC T1 processor. Sun T6300, 1.4 GHz UltraSPARC T1 processor.
    ('sun', 'ultrasparc', 't1-'): 0.5,  # - added at end of regex to disable this. Need to confirm on case to case basis

    # AMD EPYC 9005, 9004, 8004, 7003, 7002, 7001, 4005, 4004 Series
    # AMD Opteron 6300, 6200, 6100, 4300, 3300, 3200 Series or earlier Multicore chips
    ('amd', 'epyc', r'4[a-z0-9]{2}4'): 0.5,
    ('amd', 'epyc', r'4[a-z0-9]{2}5'): 0.5,
    ('amd', 'epyc', r'7[a-z0-9]{2}1'): 0.5,
    ('amd', 'epyc', r'7[a-z0-9]{2}2'): 0.5,
    ('amd', 'epyc', r'7[a-z0-9]{2}3'): 0.5,
    ('amd', 'epyc', r'8[a-z0-9]{2}4'): 0.5,
    ('amd', 'epyc', r'9[a-z0-9]{2}4'): 0.5,
    ('amd', 'epyc', r'9[a-z0-9]{2}5'): 0.5,
    ('amd', 'opteron', r'13\d\d'): 0.5,
    ('amd', 'opteron', r'23\d\d'): 0.5,
    ('amd', 'opteron', r'24\d\d'): 0.5,
    ('amd', 'opteron', r'32\d\d'): 0.5,
    ('amd', 'opteron', r'33\d\d'): 0.5,
    ('amd', 'opteron', r'41\d\d'): 0.5,
    ('amd', 'opteron', r'42\d\d'): 0.5,
    ('amd', 'opteron', r'43\d\d'): 0.5,
    ('amd', 'opteron', r'61\d\d'): 0.5,
    ('amd', 'opteron', r'62\d\d'): 0.5,
    ('amd', 'opteron', r'63\d\d'): 0.5,
    ('amd', 'opteron', r'83\d\d'): 0.5,
    ('amd', 'opteron', r'84\d\d'): 0.5,
    # or earlier Multicore chips
    ('amd', 'opteron', r'22\d\d'): 0.5,
    ('amd', 'opteron', r'252'): 0.5,
    ('amd', 'opteron', r'275'): 0.5,
    ('amd', 'opteron', r'285'): 0.5,
    ('amd', 'opteron', r'82\d\d'): 0.5,
    ('amd', 'opteron', r'880'): 0.5,

    # Intel Xeon 69xxP, 67xxE, 67xxP, 65xxP, 69xxP, 67xxE, 67xxP, 65xxP, 63xxP, 69xxP-B, 67xxP-B, 65xxP-B, 63xxP-B
    # Intel Xeon Platinum 92xx, Platinum HPC MAX 94xx, Platinum 8592/Q/V/+, Platinum 85xx/H/N/P/Q/U/V/Y/+, Platinum 84xx/+/H/N/P/Q/V/Y/Y+,
    # Platinum 83xxH/HL/M/P/Q/S/V/Y, Platinum 82xx, Platinum 81xx
    # Intel Xeon Gold 65xx/S/N/Q/Y/+, Gold 64xx/+/H/M/N/Q/S/U/Y/Y+, Gold 62xx, Gold 63xxH/HL/N/T/Y, Gold 61xx, Gold 55xx/U/+, Gold 54xx/+/N/S/U/Y,
    # Gold 53xx/H/S/T/Y/N, Gold 52xx, Gold 51xx
    # Intel XeonSilver 45xx/T/Y/+, Silver 44xx/T/Y/+, Silver 43xx/T/Y, Silver 42xx, Silver 41xx
    # Intel Xeon Bronze 35xxU, Bronze 34xxU, Bronze 32xx, Bronze 31xx
    # Intel Xeon E-24xx, E-23xx/G, E-22xx/G, E-21xx/G
    # Intel Xeon E7-88xx/v2/v3/v4, E7-48xx/v2/v3/v4, E7-28xx/v2, E5-46xx/v2/v3/v4, E5-26xx/v2/v3/v4, E5-24xx/v2/v3, E5-14xx-v2/v3, E3-15xx v5/v6,
    # E3-12xx/v2/v3/v4/v5/v6, E5-16xx/v2/v3/v4
    # Intel Xeon E75xx/L75xx/X75xx, E65xx/X65xx, E56xx/L56xx/X56xx, X55xx, E54xx/X54xx, X34xx, 51xx
    ('intel', 'xeon', r'6(9|7|5|3)\d\dp(-b)?'): 0.5,
    ('intel', 'xeon', r'67\d\de'): 0.5,
    ('intel', 'xeon', r'platinum 92\d\d'): 0.5,
    ('intel', 'xeon', r'platinum 85\d\d(\+|h|n|p|q|u|v|y(\+)?)?'): 0.5,
    ('intel', 'xeon', r'platinum 84\d\d(\+|h|n|p|q|v|y(\+)?)?'): 0.5,
    ('intel', 'xeon', r'platinum hpc max 94\d\d'): 0.5,
    ('intel', 'xeon', r'platinum 83\d\d(hl?|m|p|q|s|v|y)?'): 0.5,
    ('intel', 'xeon', r'platinum 82\d\d([a-z0-9]+)?'): 0.5,
    ('intel', 'xeon', r'platinum 81\d\d([a-z0-9]+)?'): 0.5,
    ('intel', 'xeon', r'gold 65\d\d(\+|s|n|q|y)?'): 0.5,
    ('intel', 'xeon', r'gold 64\d\d(\+|h|m|n|q|s|u|y(\+)?)?'): 0.5,
    ('intel', 'xeon', r'gold 63\d\d(hl?|n|t|y)?'): 0.5,
    ('intel', 'xeon', r'gold 62\d\d([a-z0-9]+)?'): 0.5,
    ('intel', 'xeon', r'gold 61\d\d([a-z0-9]+)?'): 0.5,
    ('intel', 'xeon', r'gold 55\d\d(\+|u)?'): 0.5,
    ('intel', 'xeon', r'gold 54\d\d(\+|n|s|u|y)?'): 0.5,
    ('intel', 'xeon', r'gold 53\d\d(h|s|t|y|n)?'): 0.5,
    ('intel', 'xeon', r'gold 52\d\d([a-z0-9]+)?'): 0.5,
    ('intel', 'xeon', r'gold 51\d\d([a-z0-9]+)?'): 0.5,
    ('intel', 'xeon', r'silver 45\d\d(t|y|\+)?'): 0.5,
    ('intel', 'xeon', r'silver 44\d\d(t|y|\+)?'): 0.5,
    ('intel', 'xeon', r'silver 43\d\d(t|y)?'): 0.5,
    ('intel', 'xeon', r'silver 42\d\d([a-z0-9]+)?'): 0.5,
    ('intel', 'xeon', r'silver 41\d\d([a-z0-9]+)?'): 0.5,
    ('intel', 'xeon', r'bronze 35\d\du'): 0.5,
    ('intel', 'xeon', r'bronze 34\d\du'): 0.5,
    ('intel', 'xeon', r'bronze 32\d\d([a-z0-9]+)?'): 0.5,
    ('intel', 'xeon', r'bronze 31\d\d'): 0.5,
    ('intel', 'xeon', r'[elx]34\d\d'): 0.5,
    ('intel', 'xeon', r'[elx]54\d\d'): 0.5,
    ('intel', 'xeon', r'[elx]55\d\d'): 0.5,
    ('intel', 'xeon', r'[elx]56\d\d'): 0.5,
    ('intel', 'xeon', r'e-21\d\d(g|m)?'): 0.5,
    ('intel', 'xeon', r'e-22\d\d(g|m)?'): 0.5,
    ('intel', 'xeon', r'e-23\d\d(g|m)?'): 0.5,
    ('intel', 'xeon', r'e-24\d\d(g|m)?'): 0.5,
    ('intel', 'xeon', r'[ex]65\d\d'): 0.5,
    ('intel', 'xeon', r'[elx]75\d\d'): 0.5,
    ('intel', 'xeon e7', r'28\d\d( 0| v2|$)'): 0.5,
    ('intel', 'xeon e7', r'48\d\d( 0| v2| v3| v4|$)'): 0.5,
    ('intel', 'xeon e7', r'88\d\d(l)?( 0| v2| v3| v4|$)'): 0.5,
    ('intel', 'xeon e5', r'24\d\d(l)?( 0| v2| v3|$)'): 0.5,
    ('intel', 'xeon e5', r'26\d\d([wlab])?( 0| v2| v3| v4|$)'): 0.5,
    ('intel', 'xeon e5', r'46\d\d(l)?( 0| v2| v3| v4|$)'): 0.5,
    ('intel', 'xeon e3', r'15\d\d([ml])?( v5| v6)'): 0.5,
    ('intel', 'xeon e3', r'12\d\d(l)?( 0| v2| v3| v4| v5| v6|$)'): 0.5,
    ('intel', 'xeon e5', r'14\d\d( 0| v2| v3|$)'): 0.5,
    ('intel', 'xeon e5', r'16\d\d( 0| v2| v3| v4|$)'): 0.5,
    ('intel', 'xeon', r'51\d\d'): 0.5,
    # or earlier Multicore chips
    ('intel', 'xeon', r'[elx]31\d\d'): 0.5,
    ('intel', 'xeon', r'[elx]32\d\d'): 0.5,
    ('intel', 'xeon', r'[elx]33\d\d'): 0.5,
    ('intel', 'xeon', r'[elx]52\d\d'): 0.5,
    ('intel', 'xeon', r'[elx]53\d\d'): 0.5,
    ('intel', 'xeon', r'[elx]72\d\d'): 0.5,
    ('intel', 'xeon', r'[elx]73\d\d'): 0.5,
    ('intel', 'xeon', r'[elx]74\d\d'): 0.5,
    ('intel', 'xeon', r'30\d\d'): 0.5,
    ('intel', 'xeon', r'd-15\d\d'): 0.5,
    ('intel', 'xeon', r'w-?[1234]\d\d\d($|\w)'): 0.5,  # TBD: 0.5 or 1.0 Core Factor

    # Intel Itanium Series 93XX (For Servers purchased prior to Dec 1st, 2010)
    ('intel', 'itanium', r'93\d\d-'): 0.5,  # - added at end of regex to disable this. Need to confirm on case to case basis as produced in 2010 and discontinued in 2014
    # Or earlier Multicore chips (For servers purchased prior to Dec 1st, 2010)
    ('intel', 'itanium 2', r'9000 series'): 0.5,  # Produced between 2006 and 2008
    ('intel', 'itanium 2', r'91xx-'): 0.5,  # - added at end of regex to disable this. Need to confirm on case to case basis as produced between 2007 and 2011
    ('intel', 'itanium 2', r'9100 series-'): 0.5,  # - added at end of regex to disable this. Need to confirm on case to case basis as produced between 2007 and 2011

    # Intel or AMD Desktop, Laptop/Notebook, or Netbook Multicore chips
    ('amd', '3000-series', ANY_VALUE): 0.5,
    ('amd', 'a10', ANY_VALUE): 0.5,
    ('amd', 'a12', ANY_VALUE): 0.5,
    ('amd', 'a4', ANY_VALUE): 0.5,
    ('amd', 'a6', ANY_VALUE): 0.5,
    ('amd', 'a8', ANY_VALUE): 0.5,
    ('amd', 'a9', ANY_VALUE): 0.5,
    ('amd', 'athlon 2', ANY_VALUE): 0.5,
    ('amd', 'athlon pro', ANY_VALUE): 0.5,
    ('amd', 'athlon', r'64 x2 3600\+'): 0.5,
    ('amd', 'athlon', r'^(?!64|1640b).*'): 0.5,
    ('amd', 'e1', ANY_VALUE): 0.5,
    ('amd', 'e2', ANY_VALUE): 0.5,
    ('amd', 'g-series', r'(gx-|g-[a-z0-9]{3}(?!r$))'): 0.5,
    ('amd', 'phenom', ANY_VALUE): 0.5,
    ('amd', 'pro a10', ANY_VALUE): 0.5,
    ('amd', 'pro a12', ANY_VALUE): 0.5,
    ('amd', 'pro a4', ANY_VALUE): 0.5,
    ('amd', 'pro a6', ANY_VALUE): 0.5,
    ('amd', 'pro a8', ANY_VALUE): 0.5,
    ('amd', 'ryzen 3 pro', ANY_VALUE): 0.5,
    ('amd', 'ryzen 3', ANY_VALUE): 0.5,
    ('amd', 'ryzen 5 pro', ANY_VALUE): 0.5,
    ('amd', 'ryzen 5', ANY_VALUE): 0.5,
    ('amd', 'ryzen 7 pro', ANY_VALUE): 0.5,
    ('amd', 'ryzen 7', ANY_VALUE): 0.5,
    ('amd', 'ryzen 9', ANY_VALUE): 0.5,
    ('amd', 'ryzen threadripper pro', ANY_VALUE): 0.5,
    ('amd', 'ryzen threadripper', ANY_VALUE): 0.5,
    ('amd', 'turion', ANY_VALUE): 0.5,
    ('intel', 'atom', r'^(x|p|s|c\d+|z3\d{3}|z25\d{2}|z27\d{2}|ce53\d{2}|d2\d{3}|d5\d{2}$|n5\d{2}$|n26\d{2}|n28\d{2}|(?!e3815)e38\d{2}|330)'): 0.5,
    ('intel', 'celeron', r'^(?!\d{3}([a-z]+)?$).*'): 0.5,
    ('intel', 'core 2 duo', ANY_VALUE): 0.5,
    ('intel', 'core 2 quad', ANY_VALUE): 0.5,
    ('intel', 'core 2', ANY_VALUE): 0.5,
    ('intel', 'core duo', ANY_VALUE): 0.5,
    ('intel', 'core', ANY_VALUE): 0.5,
    ('intel', 'pentium', '6805'): 0.5,
    ('intel', 'pentium', 'a1018'): 0.5,
    ('intel', 'pentium', r'^(e|g\d+|gold|(?!j6426)j|n|silver|t|(s)?u|d$|p\d+|\d{4}[a-z])'): 0.5,
    ('intel', 'pentium', r'^8\d{3}$'): 0.5,
    ('intel', 'pentium', r'^9\d\d$'): 0.5,
    ('intel', 'pentium', r'^b\d{3}$'): 0.5,
    ('intel', 'xeon', r'e-21\d\dm'): 0.5,
    ('intel', 'xeon', r'e-22\d\dm'): 0.5,
    ('intel', 'xeon', r'w-1\d{4}m'): 0.5,

    # Sun UltraSPARC T2+
    ('sun', 'ultrasparc', r't2\+'): 0.5,

    # SPARC64 VII+
    ('fujitsu', 'sparc64', r'vii\+'): 0.5,

    # SPARC64 X, SPARC64 X+, SPARC64 XII
    ('fujitsu', 'sparc64', r'x'): 0.5,
    ('fujitsu', 'sparc64', r'x\+'): 0.5,
    ('fujitsu', 'sparc64', r'xii'): 0.5,

    # SPARC T4 processor
    ('oracle', 'sparc', 't4'): 0.5,

    # SPARC T5
    ('oracle', 'sparc', 't5'): 0.5,

    # SPARC M5, SPARC M6, SPARC M7, SPARC M8
    ('oracle', 'sparc', 'm5'): 0.5,
    ('oracle', 'sparc', 'm6'): 0.5,
    ('oracle', 'sparc', 'm7'): 0.5,
    ('oracle', 'sparc', 'm8'): 0.5,

    # SPARC S7
    ('oracle', 'sparc', 's7'): 0.5,

    # Sun and Fujitsu SPARC64 Vi, VII
    ('fujitsu', 'sparc64', r'vi'): 0.75,
    ('fujitsu', 'sparc64', r'vii'): 0.75,
    ('sun', 'sparc64', r'vi'): 0.75,
    ('sun', 'sparc64', r'vii'): 0.75,

    # Sun UltraSPARC IV, IV+
    ('sun', 'ultrasparc', 'iv'): 0.75,
    ('sun', 'ultrasparc', r'iv\+'): 0.75,
    # or earlier Multicore chips

    # Sun UltraSPARC T2
    ('sun', 'ultrasparc', 't2'): 0.75,

    # HP PA-RISC
    ('hewlett packard', 'pa-risc 2.0', ANY_VALUE): 0.75,

    # IBM POWER5+
    ('ibm', 'power5+', ANY_VALUE): 0.75,
    # or earlier Multicore chips
    ('ibm', 'power4', ANY_VALUE): 0.75,
    ('ibm', 'power5', ANY_VALUE): 0.75,

    # All Single Core Chips: 1 - handled in get_oracle_cpu_core_factor
    ('sun', 'ultrasparc', 'iii'): 1,
    ('sun', 'ultrasparc', r'iii\+'): 1,
    ('sun', 'ultrasparc', 'iiii'): 1,

    # Intel Itanium Series 93XX (For servers purchased on or after Dec 1st, 2010)
    ('intel', 'itanium', r'93\d\d'): 1,

    # Intel Itanium Series 95XX
    ('intel', 'itanium', r'95\d\d'): 1,

    # IBM POWER6
    ('ibm', 'power6', ANY_VALUE): 1,

    # IBM POWER7, IBM POWER7+
    ('ibm', 'power7', ANY_VALUE): 1,
    ('ibm', 'power7+', ANY_VALUE): 1,

    # IBM POWER8, POWER9, POWER10
    ('ibm', 'power8', ANY_VALUE): 1,
    ('ibm', 'power9', ANY_VALUE): 1,
    ('ibm', 'power10', ANY_VALUE): 1,

    # IBM Z (z16, z15, z14, z13, z(EC)12, z196, z11, z10 and earlier)
    ('ibm', 'z16', ANY_VALUE): 1,
    ('ibm', 'z15', ANY_VALUE): 1,
    ('ibm', 'z14', ANY_VALUE): 1,
    ('ibm', 'z13', ANY_VALUE): 1,
    ('ibm', 'z(ec)?12', ANY_VALUE): 1,
    ('ibm', 'z196', ANY_VALUE): 1,
    ('ibm', 'z11', ANY_VALUE): 1,
    ('ibm', 'z10', ANY_VALUE): 1,

    # All Other Multicore chips
    ('amd', 'r-series', ANY_VALUE): 1,
    ('intel', 'itanium 2', r'90xx'): 1,
    ('intel', 'itanium 2', r'91xx'): 1,  # produced between 2007 and 2011
    ('intel', 'itanium 2', r'9100 series'): 1, # Added to trigger 1.0 core factor licensing for the customer. Extra info required on purchase date of the system in order to determine if core factor needs to be dropped to 0.5
    ('intel', 'itanium', r'97\d\d'): 1,
    ('intel', 'pentium', '350'): 1,
    ('intel', 'pentium', r'^1\d{3}( v2)?$'): 1,
    ('intel', 'pentium', r'^b\d{3}c$'): 1,
    ('intel', 'pentium', r'^d\d{4}$'): 1,

    # Dummy core factors
    ('dummy_processor', r'0[\.|,]25', ANY_VALUE): 0.25,
    ('dummy_processor', r'0[\.|,]5', ANY_VALUE): 0.5,
    ('dummy_processor', r'0[\.|,]75', ANY_VALUE): 0.75,
    ('dummy_processor', r'1([\.|,]0)?', ANY_VALUE): 1,
}
