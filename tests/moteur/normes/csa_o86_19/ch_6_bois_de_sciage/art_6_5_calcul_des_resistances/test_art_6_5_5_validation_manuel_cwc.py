"""
Validation de 6.5.5.2 (compression parallèle au fil d'un élément simple, CSA O86:19, p. 68 et 69) avec les
tableaux de sélection de poteau en gros bois d'oeuvre du Manuel de calcul des charpentes en bois 2021
(CWC), vol. 1, p. 190 à 201.

Les valeurs attendues viennent du manuel : elles sont indépendantes du code de Datum (CLAUDE.md). Le
manuel est dans le dépôt privé datum-retours (« Do not distribute ») : seules les valeurs de P_r sont
reprises ici, pour vérifier le calcul.

Conditions des tableaux du manuel (note 3 de chaque tableau) : durée normale (K_D = 1.0), milieu sec
(K_S = 1.0), bois non traité (K_T = 1.0), K_e = 1.0 ou K_e = 2.0 et charge concentrique. Élément seul :
K_H = 1.0. Le calcul de Datum passe par toute la chaîne du moteur :
    catégorie : poteaux et bois carrés (categorie_de_bois(), 6.2, tableau 6.3) ;
    f_c, E_05 : tableau 6.7, p. 55 (resistances_prevues(), 6.3) ;
    P_r       : phi F_c A K_Zc K_C, phi = 0.8 (verifier_compression_parallele_au_fil(), 6.5.5.2).

Ces tableaux valident aussi l'interprétation de K_Zc (6.5.5.2.4) validée avec l'utilisateur : L est la
longueur de l'élément, pas la longueur effective. Avec K_e = 2.0, K_Zc calculé avec L_e = 2 L donnerait
des valeurs plus petites que celles du manuel (ex. D-M SS 140 x 140 mm, L = 2.0 m : 110 kN au manuel).

Le manuel arrondit P_r à 3 chiffres significatifs (en kN) : la tolérance est la moitié du dernier
chiffre affiché (ex. 85.3 kN : +/- 0.05 kN ; 1040 kN : +/- 5 kN).

Une case vide du manuel veut dire que l'élancement dépasse 50 (note 2) : le moteur doit alors refuser le
calcul (6.5.5.2.2).

Format des tableaux transcrits ci-dessous : une ligne par longueur L (m, première colonne), puis les
valeurs de P_r (kN) dans l'ordre des colonnes du manuel ; « - » = case vide.
    Douglas-mélèze et pruche-sapin (10 colonnes) : 140 x 140, 191 x 191, 241 x 241, 292 x 292 (P_r),
        140 x 191, 191 x 241, 241 x 292 (P_rx puis P_ry pour chacune) ;
    É-P-S et nordiques (7 colonnes) : 140 x 140, 191 x 191, 241 x 241 (P_r), 140 x 191 et 191 x 241
        (P_rx puis P_ry).
P_rx est la résistance au flambage autour de l'axe X-X, donc selon d : P_r(d) dans Datum ; P_ry est
selon b : P_r(b).
"""

import math

import pytest

from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_2_materiaux import categorie_de_bois
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_3_resistances_prevues_et_modules_d_elasticite import (  # noqa: E501
    resistances_prevues,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances.art_6_5_5_resistance_a_la_compression_parallele_au_fil import (  # noqa: E501
    C_C,
    L_e,
    verifier_compression_parallele_au_fil,
)

# Colonnes des tableaux : (b, d, axe), b et d en mm ; axe = None pour une pièce carrée (P_r), "d" pour
# P_rx (flambage selon d) et "b" pour P_ry (flambage selon b)
COLONNES_10 = (
    (140, 140, None), (191, 191, None), (241, 241, None), (292, 292, None),
    (140, 191, "d"), (140, 191, "b"),
    (191, 241, "d"), (191, 241, "b"),
    (241, 292, "d"), (241, 292, "b"),
)
COLONNES_7 = (
    (140, 140, None), (191, 191, None), (241, 241, None),
    (140, 191, "d"), (140, 191, "b"),
    (191, 241, "d"), (191, 241, "b"),
)

# Clé : (code du groupe d'essences, code de la classe, K_e). Groupes d'essences de la base de données
# (tableau 6.7) : df = Douglas-mélèze, hf = pruche-sapin, spf = É-P-S, ns = nordiques ; classes : ss =
# Select Structural, n1 = No 1, n2 = No 2. Pages du manuel, vol. 1 (page imprimée).
MANUEL = {
    # --- Douglas-mélèze, Select Structural (p. 190)
    ("df", "ss", 1): """
        2.0  227  447  714  1040  328   309   566   564   856  865
        2.5  194  411  675  992   301   265   535   519   819  817
        3.0  162  373  634  947   273   220   502   470   782  768
        3.5  132  333  590  902   244   180   468   420   744  715
        4.0  106  293  545  854   215   145   432   369   705  660
        4.5  85.3 255  498  804   187   116   395   321   663  603
        5.0  68.5 219  452  752   161   93.5  358   277   620  547
        5.5  55.3 188  406  699   138   75.4  322   238   577  492
        6.0  44.9 161  364  646   118   61.3  288   203   533  440
        6.5  36.8 138  324  595   101   50.2  257   174   491  392
        7.0  30.4 118  287  545   86.3  41.5  228   149   449  348
        7.5  -    101  255  497   74.1  -     202   127   410  308
        8.0  -    86.9 225  452   63.7  -     179   110   373  273
        8.5  -    75.1 200  411   55.1  -     158   94.8  339  242
        9.0  -    65.1 177  372   47.7  -     140   82.2  307  214
    """,
    ("df", "ss", 2): """
        2.0  110  311  585  920   228   151   464   392   763  709
        2.5  70.3 230  480  810   168   95.9  380   290   667  582
        3.0  45.7 167  382  688   122   62.4  303   210   568  463
        3.5  30.8 121  299  575   88.6  42.0  237   152   474  362
        4.0  -    88.6 233  473   65.0  -     184   112   391  282
        4.5  -    66.1 181  387   48.4  -     144   83.4  319  220
        5.0  -    -    142  315   -     -     113   -     260  173
        5.5  -    -    113  258   -     -     89.5  -     213  137
        6.0  -    -    90.5 212   -     -     71.7  -     175  110
        6.5  -    -    -    175   -     -     -     -     144  -
        7.0  -    -    -    145   -     -     -     -     120  -
    """,
    # --- Douglas-mélèze, No 1 (p. 191)
    ("df", "n1", 1): """
        2.0  198  393  629  915   288   270   499   496   756  763
        2.5  168  360  593  874   264   229   470   454   722  719
        3.0  138  324  556  834   238   189   440   409   688  673
        3.5  112  288  515  791   211   153   409   363   653  625
        4.0  89.5 251  474  747   184   122   375   317   617  574
        4.5  71.3 217  431  701   159   97.3  341   274   578  522
        5.0  57.0 186  389  653   136   77.8  308   235   539  471
        5.5  45.8 159  348  605   116   62.5  276   200   499  421
        6.0  37.1 135  310  557   99.0  50.6  245   170   460  375
        6.5  30.3 115  274  510   84.3  41.3  217   145   421  332
        7.0  25.0 98.0 242  465   71.8  34.1  192   124   384  294
        7.5  -    83.8 214  423   61.4  -     170   106   349  259
        8.0  -    71.9 189  383   52.7  -     150   90.7  316  229
        8.5  -    62.0 167  347   45.4  -     132   78.2  286  202
        9.0  -    53.6 147  313   39.3  -     117   67.7  259  178
    """,
    ("df", "n1", 2): """
        2.0  92.8 266  508  808   195   127   403   336   667  616
        2.5  58.4 194  412  701   143   79.6  327   245   578  500
        3.0  37.7 140  325  592   102   51.4  258   176   489  394
        3.5  25.3 100  252  490   73.6  34.5  200   127   405  305
        4.0  -    73.2 195  400   53.7  -     154   92.4  330  236
        4.5  -    54.4 151  325   39.9  -     120   68.6  268  183
        5.0  -    -    118  263   -     -     93.4  -     217  143
        5.5  -    -    93.1 214   -     -     73.8  -     177  113
        6.0  -    -    74.4 175   -     -     58.9  -     145  90.1
        6.5  -    -    -    144   -     -     -     -     119  -
        7.0  -    -    -    120   -     -     -     -     98.7 -
    """,
    # --- Douglas-mélèze, No 2 (p. 192)
    ("df", "n2", 1): """
        2.0  129  247  391  566   181   175   310   312   467  474
        2.5  113  231  373  544   169   155   295   291   449  451
        3.0  97.5 213  353  523   156   133   280   269   431  428
        3.5  82.3 194  334  501   142   112   264   245   414  404
        4.0  68.4 175  312  479   128   93.3  248   221   395  379
        4.5  56.4 156  291  456   114   76.9  230   197   376  352
        5.0  46.3 138  268  432   101   63.2  213   174   357  325
        5.5  38.1 121  246  407   88.4  51.9  195   152   336  298
        6.0  31.4 105  224  382   77.1  42.8  178   133   315  272
        6.5  26.0 91.5 203  357   67.1  35.5  161   115   295  246
        7.0  21.7 79.6 184  332   58.3  29.6  145   100   274  222
        7.5  -    69.2 165  307   50.7  -     131   87.3  254  200
        8.0  -    60.2 148  284   44.1  -     118   76.0  234  180
        8.5  -    52.5 133  261   38.5  -     106   66.3  216  161
        9.0  -    46.0 119  240   33.7  -     94.7  58.0  198  145
    """,
    ("df", "n2", 2): """
        2.0  71.6 187  337  520   137   97.6  267   236   429  409
        2.5  47.8 145  287  466   106   65.2  227   183   385  348
        3.0  32.1 110  237  409   80.3  43.8  188   138   338  288
        3.5  22.0 82.1 192  353   60.2  30.1  153   104   291  233
        4.0  -    61.7 154  299   45.2  -     122   77.8  247  187
        4.5  -    46.8 123  251   34.3  -     97.7  59.1  207  149
        5.0  -    -    98.7 210   -     -     78.2  -     173  120
        5.5  -    -    79.4 175   -     -     62.9  -     144  96.2
        6.0  -    -    64.4 146   -     -     51.0  -     120  78.0
        6.5  -    -    -    122   -     -     -     -     101  -
        7.0  -    -    -    103   -     -     -     -     84.7 -
    """,
    # --- Pruche-sapin, Select Structural (p. 193)
    ("hf", "ss", 1): """
        2.0  187  368  586  850   270   256   464   464   702  710
        2.5  162  339  554  814   249   220   439   428   672  672
        3.0  135  309  522  778   226   185   414   389   642  632
        3.5  111  277  488  742   203   152   386   349   613  591
        4.0  90.3 245  452  704   179   123   358   309   581  547
        4.5  72.8 214  414  665   157   99.4  328   270   549  502
        5.0  58.8 185  377  623   136   80.2  299   234   515  457
        5.5  47.6 160  341  582   117   65.0  270   202   480  413
        6.0  38.8 137  306  539   101   52.9  243   173   445  371
        6.5  31.9 118  274  498   86.3  43.5  217   149   411  332
        7.0  26.4 101  244  457   74.1  36.0  193   128   378  295
        7.5  -    86.9 217  419   63.7  -     172   110   346  263
        8.0  -    75.0 192  382   54.9  -     152   94.6  315  233
        8.5  -    64.9 171  348   47.5  -     135   81.9  287  207
        9.0  -    56.4 152  317   41.3  -     120   71.1  261  184
    """,
    ("hf", "ss", 2): """
        2.0  93.9 260  486  763   191   128   385   328   630  589
        2.5  60.4 194  402  670   143   82.3  318   245   553  487
        3.0  39.5 142  322  575   104   53.9  255   179   475  391
        3.5  26.7 104  254  483   76.1  36.4  201   131   399  308
        4.0  -    76.5 199  401   56.1  -     158   96.5  331  241
        4.5  -    57.2 156  329   41.9  -     124   72.2  272  189
        5.0  -    -    123  270   -     -     97.3  -     223  149
        5.5  -    -    97.6 221   -     -     77.4  -     183  118
        6.0  -    -    78.4 182   -     -     62.1  -     150  95.0
        6.5  -    -    -    151   -     -     -     -     125  -
        7.0  -    -    -    126   -     -     -     -     104  -
    """,
    # --- Pruche-sapin, No 1 (p. 194)
    ("hf", "n1", 1): """
        2.0  165  325  518  752   238   225   410   410   621  628
        2.5  142  299  490  720   219   193   388   377   594  593
        3.0  119  272  461  688   199   162   365   343   568  558
        3.5  97.0 243  430  655   178   132   341   307   541  521
        4.0  78.5 214  397  621   157   107   315   271   513  481
        4.5  63.2 187  364  585   137   86.2  288   236   483  441
        5.0  50.9 162  331  548   119   69.4  262   204   453  401
        5.5  41.1 139  298  511   102   56.1  236   175   422  361
        6.0  33.5 119  267  473   87.3  45.7  212   150   390  324
        6.5  27.5 102  239  436   74.8  37.5  189   129   360  289
        7.0  22.7 87.4 212  400   64.1  31.0  168   110   330  257
        7.5  -    75.1 188  366   55.1  -     149   94.8  302  228
        8.0  -    64.7 167  333   47.4  -     132   81.7  275  202
        8.5  -    56.0 148  303   41.0  -     117   70.6  250  179
        9.0  -    48.6 131  275   35.6  -     104   61.3  227  159
    """,
    ("hf", "n1", 2): """
        2.0  81.6 228  427  673   167   111   339   287   555  518
        2.5  52.2 169  352  589   124   71.2  279   214   487  426
        3.0  34.1 123  281  504   90.4  46.5  223   156   416  341
        3.5  23.0 89.8 221  422   65.8  31.3  175   113   349  268
        4.0  -    66.0 172  349   48.4  -     137   83.3  288  209
        4.5  -    49.3 135  286   36.1  -     107   62.2  236  163
        5.0  -    -    106  234   -     -     84.0  -     193  128
        5.5  -    -    84.2 191   -     -     66.7  -     158  102
        6.0  -    -    67.5 157   -     -     53.5  -     130  81.8
        6.5  -    -    -    130   -     -     -     -     107  -
        7.0  -    -    -    108   -     -     -     -     89.4 -
    """,
    # --- Pruche-sapin, No 2 (p. 195)
    ("hf", "n2", 1): """
        2.0  106  202  319  461   148   145   253   255   381  387
        2.5  94.2 189  304  444   139   129   241   239   366  369
        3.0  82.0 176  290  427   129   112   230   222   352  351
        3.5  70.0 161  274  410   118   95.5  218   204   339  333
        4.0  58.8 147  258  393   107   80.2  205   185   325  313
        4.5  49.0 132  242  376   96.5  66.8  192   166   310  293
        5.0  40.6 117  224  358   85.9  55.4  178   148   295  272
        5.5  33.6 104  207  339   75.9  45.9  164   131   279  251
        6.0  27.9 91.0 190  319   66.7  38.1  151   115   263  230
        6.5  23.2 79.7 173  300   58.4  31.7  137   101   247  210
        7.0  19.5 69.7 157  280   51.1  26.5  125   88.0  231  191
        7.5  -    61.0 143  261   44.7  -     113   76.9  215  173
        8.0  -    53.3 129  242   39.1  -     102   67.3  200  156
        8.5  -    46.7 116  224   34.2  -     92.1  58.9  185  141
        9.0  -    41.0 105  207   30.1  -     82.9  51.7  171  127
    """,
    ("hf", "n2", 2): """
        2.0  61.7 157  279  427   115   84.2  221   198   353  338
        2.5  42.0 124  241  386   90.8  57.3  191   156   319  291
        3.0  28.6 95.1 202  342   69.7  39.0  160   120   283  244
        3.5  19.8 72.1 166  298   52.9  27.0  131   91.0  246  201
        4.0  -    54.7 134  256   40.1  -     106   69.1  211  163
        4.5  -    41.9 108  217   30.7  -     85.8  52.8  179  131
        5.0  -    -    87.4 183   -     -     69.3  -     151  106
        5.5  -    -    70.8 153   -     -     56.1  -     127  85.7
        6.0  -    -    57.7 129   -     -     45.7  -     106  69.9
        6.5  -    -    -    108   -     -     -     -     89.5 -
        7.0  -    -    -    91.6  -     -     -     -     75.6 -
    """,
    # --- É-P-S, Select Structural (p. 196)
    ("spf", "ss", 1): """
        2.0  164  322  513   236   223   407   406
        2.5  141  296  485   217   192   385   374
        3.0  118  269  456   197   161   362   340
        3.5  96.5 241  426   177   132   338   304
        4.0  78.1 213  394   156   107   312   269
        4.5  62.9 186  361   136   85.9  286   235
        5.0  50.7 161  328   118   69.2  260   203
        5.5  41.0 138  296   101   56.0  235   175
        6.0  33.4 119  266   87.0  45.6  211   150
        6.5  27.4 102  237   74.5  37.4  188   128
        7.0  22.7 87.2 211   63.9  30.9  167   110
        7.5  -    74.9 187   54.9  -     149   94.5
        8.0  -    64.6 166   47.3  -     132   81.5
        8.5  -    55.8 148   40.9  -     117   70.5
        9.0  -    48.5 131   35.5  -     104   61.2
    """,
    ("spf", "ss", 2): """
        2.0  81.3 226  424   166   111   336   285
        2.5  52.1 169  349   124   71.0  277   213
        3.0  34.0 123  280   90.1  46.4  222   155
        3.5  22.9 89.5 220   65.6  31.3  174   113
        4.0  -    65.9 172   48.3  -     136   83.1
        4.5  -    49.2 134   36.1  -     107   62.1
        5.0  -    -    106   -     -     83.8  -
        5.5  -    -    84.0  -     -     66.6  -
        6.0  -    -    67.4  -     -     53.4  -
    """,
    # --- É-P-S, No 1 (p. 197)
    ("spf", "n1", 1): """
        2.0  143  282  450   207   195   357   356
        2.5  122  259  425   190   167   337   327
        3.0  102  235  399   172   139   316   296
        3.5  82.8 209  372   153   113   295   264
        4.0  66.7 184  343   135   90.9  272   232
        4.5  53.5 160  313   117   72.9  248   202
        5.0  42.9 138  284   101   58.6  225   174
        5.5  34.6 118  255   86.6  47.3  202   149
        6.0  28.1 101  228   74.0  38.4  181   127
        6.5  23.0 86.3 203   63.2  31.4  161   109
        7.0  19.0 73.8 180   54.1  26.0  143   93.1
        7.5  -    63.3 160   46.4  -     127   79.9
        8.0  -    54.4 141   39.9  -     112   68.7
        8.5  -    47.0 125   34.5  -     99.2  59.3
        9.0  -    40.8 111   29.9  -     87.8  51.4
    """,
    ("spf", "n1", 2): """
        2.0  69.2 195  368   143   94.5  292   246
        2.5  44.0 144  302   106   60.1  239   182
        3.0  28.6 104  240   76.6  39.0  190   132
        3.5  19.3 75.7 188   55.5  26.3  149   95.5
        4.0  -    55.5 146   40.7  -     116   70.0
        4.5  -    41.4 114   30.3  -     90.1  52.2
        5.0  -    -    89.2  -     -     70.7  -
        5.5  -    -    70.7  -     -     56.0  -
        6.0  -    -    56.6  -     -     44.9  -
    """,
    # --- É-P-S, No 2 (p. 198)
    ("spf", "n2", 1): """
        2.0  93.0 178  282   131   127   224   225
        2.5  82.2 167  269   122   112   213   210
        3.0  71.0 154  255   113   96.9  202   194
        3.5  60.2 141  241   103   82.1  191   178
        4.0  50.2 127  226   93.3  68.5  179   161
        4.5  41.5 114  211   83.3  56.6  167   143
        5.0  34.2 101  195   73.8  46.7  155   127
        5.5  28.2 88.5 179   64.9  38.5  142   112
        6.0  23.3 77.4 164   56.7  31.8  130   97.7
        6.5  19.3 67.5 149   49.5  26.4  118   85.2
        7.0  16.2 58.8 135   43.1  22.0  107   74.2
        7.5  -    51.2 121   37.5  -     96.2  64.6
        8.0  -    44.6 109   32.7  -     86.6  56.3
        8.5  -    39.0 98.2  28.6  -     77.9  49.2
        9.0  -    34.2 88.2  25.0  -     69.9  43.1
    """,
    ("spf", "n2", 2): """
        2.0  52.6 136  244   100   71.7  194   172
        2.5  35.3 106  209   77.8  48.2  165   134
        3.0  23.8 80.7 174   59.2  32.5  138   102
        3.5  16.4 60.7 141   44.5  22.4  112   76.6
        4.0  -    45.8 114   33.6  -     90.1  57.8
        4.5  -    34.8 91.2  25.5  -     72.3  43.9
        5.0  -    -    73.2  -     -     58.0  -
        5.5  -    -    59.0  -     -     46.8  -
        6.0  -    -    47.9  -     -     38.0  -
    """,
    # --- Nordiques, Select Structural (p. 199)
    ("ns", "ss", 1): """
        2.0  127  246  391   181   174   310   311
        2.5  111  229  371   168   152   294   289
        3.0  95.0 210  351   154   130   278   265
        3.5  79.4 191  330   140   108   262   241
        4.0  65.5 171  308   125   89.3  244   216
        4.5  53.6 151  286   111   73.1  226   191
        5.0  43.8 133  262   97.3  59.7  208   167
        5.5  35.8 116  239   84.8  48.8  190   146
        6.0  29.4 100  217   73.6  40.1  172   127
        6.5  24.3 86.9 196   63.7  33.1  155   110
        7.0  20.2 75.2 176   55.1  27.5  140   94.9
        7.5  -    65.1 158   47.7  -     125   82.2
        8.0  -    56.5 141   41.4  -     112   71.3
        8.5  -    49.2 126   36.0  -     100   62.0
        9.0  -    42.9 113   31.4  -     89.5  54.1
    """,
    ("ns", "ss", 2): """
        2.0  68.4 182  333   133   93.3  264   230
        2.5  45.1 140  280   102   61.5  222   176
        3.0  30.0 104  230   76.5  40.9  182   132
        3.5  20.5 77.5 184   56.8  27.9  146   97.7
        4.0  -    57.8 147   42.4  -     116   72.9
        4.5  -    43.7 116   32.0  -     92.2  55.1
        5.0  -    -    92.6  -     -     73.4  -
        5.5  -    -    74.2  -     -     58.8  -
        6.0  -    -    59.9  -     -     47.5  -
    """,
    # --- Nordiques, No 1 (p. 200)
    ("ns", "n1", 1): """
        2.0  114  220  349   161   155   277   278
        2.5  100  205  332   150   136   263   258
        3.0  85.3 188  314   138   116   249   238
        3.5  71.5 171  296   125   97.5  234   216
        4.0  59.0 153  276   112   80.5  219   193
        4.5  48.4 136  256   100   66.0  203   172
        5.0  39.5 119  236   87.5  53.9  187   151
        5.5  32.4 104  215   76.4  44.2  170   131
        6.0  26.6 90.5 195   66.3  36.3  155   114
        6.5  22.0 78.4 176   57.5  30.0  140   99.0
        7.0  18.3 67.9 159   49.8  25.0  126   85.7
        7.5  -    58.9 142   43.2  -     113   74.3
        8.0  -    51.1 127   37.5  -     101   64.5
        8.5  -    44.5 114   32.6  -     90.4  56.2
        9.0  -    38.9 102   28.5  -     80.8  49.0
    """,
    ("ns", "n1", 2): """
        2.0  61.7 164  298   120   84.1  236   206
        2.5  40.7 126  252   92.1  55.6  199   159
        3.0  27.2 94.2 206   69.0  37.1  164   119
        3.5  18.6 70.0 166   51.3  25.3  132   88.4
        4.0  -    52.3 132   38.4  -     105   66.0
        4.5  -    39.6 105   29.0  -     83.3  49.9
        5.0  -    -    83.8  -     -     66.4  -
        5.5  -    -    67.2  -     -     53.3  -
        6.0  -    -    54.3  -     -     43.1  -
    """,
    # --- Nordiques, No 2 (p. 201)
    ("ns", "n2", 1): """
        2.0  71.8 136  215   100   97.9  170   172
        2.5  64.2 128  205   93.9  87.6  163   162
        3.0  56.3 119  196   87.4  76.8  155   151
        3.5  48.4 110  186   80.6  66.0  147   139
        4.0  40.9 100  175   73.5  55.9  139   127
        4.5  34.3 90.6 165   66.4  46.8  130   114
        5.0  28.6 81.1 153   59.4  39.0  122   102
        5.5  23.8 72.0 142   52.8  32.5  113   90.9
        6.0  19.8 63.6 131   46.6  27.1  104   80.3
        6.5  16.6 56.0 120   41.0  22.6  95.0  70.6
        7.0  13.9 49.1 109   36.0  19.0  86.7  62.0
        7.5  -    43.1 99.4  31.6  -     78.8  54.4
        8.0  -    37.8 90.2  27.7  -     71.5  47.7
        8.5  -    33.2 81.6  24.4  -     64.7  41.9
        9.0  -    29.3 73.8  21.4  -     58.5  36.9
    """,
    ("ns", "n2", 2): """
        2.0  43.0 108  190   78.8  58.7  150   136
        2.5  29.6 85.8 165   62.9  40.4  130   108
        3.0  20.3 66.6 139   48.8  27.8  110   84.0
        3.5  14.2 50.9 115   37.3  19.4  91.3  64.3
        4.0  -    38.9 94.2  28.5  -     74.6  49.1
        4.5  -    29.9 76.5  21.9  -     60.6  37.7
        5.0  -    -    62.0  -     -     49.1  -
        5.5  -    -    50.4  -     -     40.0  -
        6.0  -    -    41.2  -     -     32.7  -
    """,
}


# Écarts du manuel (2 cases sur toutes les cases du tableau D-M SS, K_e = 2.0, 292 x 292 mm) : le calcul
# à la main selon la norme donne une autre valeur que le manuel. Ces cases sont vérifiées à part, avec le
# calcul à la main (test_ecart_du_manuel_d_m_ss_292_mm), et signalées à l'utilisateur. Toutes les autres
# cases du même tableau (même formule, mêmes f_c et E_05) concordent.
ECARTS_DU_MANUEL = {
    ("df", "ss", 2, 2000, 292, 292, None): 920,  # kN au manuel ; 924 kN selon la norme
    ("df", "ss", 2, 2500, 292, 292, None): 810,  # kN au manuel ; 808 kN selon la norme
}


def _tolerance_d_arrondi(valeur_du_manuel: float) -> float:
    """
    Moitié du dernier chiffre d'une valeur arrondie à 3 chiffres significatifs, kN.

    Ex. 85.3 kN : 0.05 kN ; 227 kN : 0.5 kN ; 1040 kN : 5 kN.
    """
    exposant = math.floor(math.log10(abs(valeur_du_manuel)))
    return 0.5 * 10 ** (exposant - 2)


def _P_r_du_moteur_en_kN(essence: str, classe: str, b: float, d: float, L: float, K_e: float,
                         axe: str | None) -> float:
    """
    P_r (kN) calculée par le moteur, aux conditions des tableaux du manuel.

    Args:
        essence (str): Code du groupe d'essences (base de données).
        classe (str): Code de la classe (base de données).
        b, d (float): Largeur et hauteur de l'élément, mm.
        L (float): Longueur de l'élément, mm (aussi l'entraxe des appuis latéraux).
        K_e (float): Coefficient de longueur effective (1.0 ou 2.0).
        axe (str | None): None pour P_r (plus petite des deux), "d" pour P_rx, "b" pour P_ry.

    Returns:
        float: P_r, kN.
    """
    categorie = categorie_de_bois(b, d)
    assert categorie == "Post"  # toutes les sections des tableaux sont des poteaux et bois carrés
    resistances = resistances_prevues(categorie, essence, classe)

    # Pour P_rx ou P_ry seule, l'autre axe est considéré comme appuyé latéralement sur toute sa longueur
    # (entraxe égal à la dimension, donc C_C = 1) : il ne change pas P_r de l'axe vérifié, et le moteur
    # ne refuse pas le calcul quand l'élancement de l'autre axe dépasse 50 (case vide du manuel).
    L_selon_b, K_e_selon_b = (L, K_e) if axe in (None, "b") else (b, 1)
    L_selon_d, K_e_selon_d = (L, K_e) if axe in (None, "d") else (d, 1)

    r = verifier_compression_parallele_au_fil(
        b=b, d=d, L=L, L_selon_b=L_selon_b, L_selon_d=L_selon_d,
        f_c=resistances.f_c, E_05=resistances.E_05,
        K_e_selon_b=K_e_selon_b, K_e_selon_d=K_e_selon_d,
    )
    symbole = {None: "P_r", "b": "P_{r(b)}", "d": "P_{r(d)}"}[axe]
    return r.etape(symbole).valeur / 1000  # N -> kN


def _cases():
    """Toutes les cases des tableaux du manuel : (essence, classe, K_e, L (mm), b, d, axe, valeur)."""
    for (essence, classe, K_e), tableau in MANUEL.items():
        for ligne in tableau.strip().splitlines():
            L_en_m, *valeurs = ligne.split()
            colonnes = COLONNES_10 if len(valeurs) == len(COLONNES_10) else COLONNES_7
            assert len(valeurs) == len(colonnes), ligne
            for (b, d, axe), valeur in zip(colonnes, valeurs):
                L = round(float(L_en_m) * 1000)  # m -> mm
                yield essence, classe, K_e, L, b, d, axe, None if valeur == "-" else float(valeur)


def _identifiant(essence, classe, K_e, L, b, d, axe):
    nom_de_l_axe = {None: "P_r", "b": "P_ry", "d": "P_rx"}[axe]
    return f"{essence}-{classe}-Ke{K_e}-{b}x{d}-L{L}-{nom_de_l_axe}"


CAS_AVEC_VALEUR = [
    pytest.param(*cas, id=_identifiant(*cas[:7]))
    for cas in _cases()
    if cas[7] is not None and cas[:7] not in ECARTS_DU_MANUEL
]
CAS_VIDES = [pytest.param(*cas[:7], id=_identifiant(*cas[:7])) for cas in _cases() if cas[7] is None]


def test_nombre_de_cases_transcrites():
    # 4 tableaux de 10 colonnes x 2 (K_e = 1.0 : 15 lignes ; K_e = 2.0 : 11 lignes), puis 4 tableaux de
    # 7 colonnes x 2 (K_e = 1.0 : 15 lignes ; K_e = 2.0 : 9 lignes), pour 3 classes chacun :
    # 3 x (2 x 10 x (15 + 11) + 2 x 7 x (15 + 9)) = 3 x (520 + 336) = 2568 cases
    assert len(list(_cases())) == 2568


@pytest.mark.parametrize("essence, classe, K_e, L, b, d, axe, P_r_du_manuel", CAS_AVEC_VALEUR)
def test_poteaux_en_gros_bois(essence, classe, K_e, L, b, d, axe, P_r_du_manuel):
    P_r = _P_r_du_moteur_en_kN(essence, classe, b, d, L, K_e, axe)
    assert P_r == pytest.approx(P_r_du_manuel, abs=_tolerance_d_arrondi(P_r_du_manuel))


@pytest.mark.parametrize("essence, classe, K_e, L, b, d, axe", CAS_VIDES)
def test_case_vide_du_manuel_elancement_superieur_a_50(essence, classe, K_e, L, b, d, axe):
    # Case vide (note 2 du manuel) : C_C = K_e L / dimension > 50, refusé par 6.5.5.2.2
    dimension = d if axe == "d" else b  # pièce carrée : b = d
    with pytest.raises(ValueError):
        C_C(L_e(K_e, L), dimension)


def test_calcul_a_la_main_nordiques_n1_140_mm():
    # Contrôle à la main d'une case du manuel (p. 200), nordiques No 1, 140 x 140 mm, L = 2.0 m,
    # K_e = 1.0 : f_c = 6.7 MPa, E_05 = 5000 MPa (tableau 6.7, p. 55)
    # K_Zc = 6.3 x (140 mm x 2000 mm)^-0.13 = 6.3 x 280 000^-0.13 = 6.3 x 0.195 83 = 1.2337 (<= 1.3)
    # C_C = 1.0 x 2000 mm / 140 mm = 14.286
    # K_C = [1 + 6.7 MPa x 1.2337 x 14.286³ / (35 x 5000 MPa)]^-1 = [1 + 24 099 / 175 000]^-1 = 0.878 96
    # P_r = 0.8 x 6.7 MPa x 19 600 mm² x 1.2337 x 0.878 96 = 113 920 N = 114 kN (manuel : 114 kN)
    assert _P_r_du_moteur_en_kN("ns", "n1", 140, 140, 2000, 1, None) == pytest.approx(113.920, abs=0.001)


def test_calcul_a_la_main_k_zc_avec_la_longueur_de_l_element():
    # Nordiques No 1, 140 x 140 mm, L = 2.0 m, K_e = 2.0 (manuel, p. 200 : 61.7 kN)
    # K_Zc = 1.2337 avec L = 2000 mm (longueur de l'élément, pas L_e = 4000 mm)
    # C_C = 2.0 x 2000 mm / 140 mm = 28.571
    # K_C = [1 + 6.7 MPa x 1.2337 x 28.571³ / (35 x 5000 MPa)]^-1 = [1 + 192 788 / 175 000]^-1 = 0.475 82
    # P_r = 0.8 x 6.7 MPa x 19 600 mm² x 1.2337 x 0.475 82 = 61 670 N = 61.7 kN (manuel : 61.7 kN)
    # Avec L_e = 4000 mm dans K_Zc, K_Zc serait 1.1274 et P_r plus petite : le manuel prend bien L.
    assert _P_r_du_moteur_en_kN("ns", "n1", 140, 140, 2000, 2, None) == pytest.approx(61.670, abs=0.001)


def test_ecart_du_manuel_d_m_ss_292_mm():
    # Douglas-mélèze SS, 292 x 292 mm, L = 2.0 m, K_e = 2.0 (manuel, p. 190 : 920 kN)
    # f_c = 13.8 MPa, E_05 = 8000 MPa (tableau 6.7, p. 55)
    # K_Zc = 6.3 x (292 mm x 2000 mm)^-0.13 = 6.3 x 584 000^-0.13 = 1.1213
    # C_C = 2.0 x 2000 mm / 292 mm = 13.699
    # K_C = [1 + 13.8 MPa x 1.1213 x 13.699³ / (35 x 8000 MPa)]^-1 = [1 + 39 776 / 280 000]^-1 = 0.875 61
    # P_r = 0.8 x 13.8 MPa x 85 264 mm² x 1.1213 x 0.875 61 = 924 175 N = 924 kN (manuel : 920 kN)
    assert _P_r_du_moteur_en_kN("df", "ss", 292, 292, 2000, 2, None) == pytest.approx(924.175, abs=0.001)
    # L = 2.5 m : K_Zc = 1.0892, C_C = 17.123, K_C = 0.787 70 ; P_r = 807 614 N = 808 kN (manuel : 810 kN)
    assert _P_r_du_moteur_en_kN("df", "ss", 292, 292, 2500, 2, None) == pytest.approx(807.614, abs=0.001)
