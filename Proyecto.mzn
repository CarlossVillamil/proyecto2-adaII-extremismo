% =====================================================================
%  Proyecto II - ADA II - MinPol
%  Minimizar la polarización de una población (modelo MIP genérico)
% =====================================================================
%
%  Idea clave del modelo (para el informe):
%    Pol(p,v) = sum_i pf_i * |v_i - mediana|.
%    La mediana es el punto que MINIMIZA la suma de desviaciones absolutas,
%    y ese mínimo siempre se alcanza en el valor de alguna opinión v_k.
%    Por eso:   Pol = min_k  D_k,   con   D_k = sum_i pf_i * |v_i - v_k|.
%    Como |v_i - v_k| es una CONSTANTE (dato), cada D_k es lineal en pf.
%    Esto vale para n par o impar y sin importar si v viene ordenado,
%    y evita tener que ordenar personas dentro del modelo.
%    Se elige la opinión de referencia k con binarias y[k] (big-M), lo que
%    deja un MIP puro que COIN-BC / HiGHS resuelven con Branch and Bound.
% =====================================================================

% ----------------------------- Parámetros ----------------------------
% Nombres iguales a los .dzn de la batería del profesor (costo, MaxMovs).
int: n;                                   % número de personas
int: m;                                   % número de opiniones
set of int: OP = 1..m;

array[OP] of int:          p;             % distribución inicial
array[OP] of float:        v;             % valor de cada opinión, en [0,1]
array[OP] of float:        ce;            % costo extra si la opinión destino estaba vacía
array[OP, OP] of float:    costo;         % costo individual de mover i -> j
float:                     ct;            % costo total máximo
int:                       MaxMovs;       % número máximo de movimientos

% ----------------------------- Validación de datos -------------------
constraint assert(sum(p) = n, "La suma de p debe ser igual a n");
constraint assert(forall(i in OP)(p[i] >= 0), "p debe ser no negativo");
constraint assert(forall(i in OP)(costo[i,i] = 0.0), "costo[i,i] debe ser 0");

% ----------------------------- Constantes derivadas ------------------
% Costo unitario real de mover una persona de i a j (según el enunciado):
%   costo[i,j] * (1 + p[i]/n)  +  ce[j]  si p[j] = 0
array[OP, OP] of float: cu =
  array2d(OP, OP, [ costo[i,j] * (1.0 + int2float(p[i]) / int2float(n))
                    + (if p[j] = 0 then ce[j] else 0.0 endif)
                  | i, j in OP ]);

% Distancias constantes entre valores de opiniones
array[OP, OP] of float: d = array2d(OP, OP, [ abs(v[i] - v[k]) | i, k in OP ]);

% Cota superior (big-M) para cualquier D_k
float: bigM = int2float(n) * (max(v) - min(v));

% ----------------------------- Variables -----------------------------
% x[i,j] = número de personas que pasan de la opinión i a la opinión j
array[OP, OP] of var 0..n: x;

% Distribución final
array[OP] of var 0..n: pf;

% y[k] = 1 si la opinión k se usa como referencia (mediana)
array[OP] of var 0..1: y;

% Polarización resultante (función objetivo)
var 0.0..bigM: pol;

% ----------------------------- Restricciones -------------------------
% (R1) No se mueve nadie de una opinión a sí misma
constraint forall(i in OP)(x[i,i] = 0);

% (R2) No se puede mover más gente de la que había inicialmente en i
constraint forall(i in OP)(sum(j in OP)(x[i,j]) <= p[i]);

% (R3) Conservación: distribución final = inicial - salen + llegan
constraint forall(j in OP)(
  pf[j] = p[j] - sum(k in OP)(x[j,k]) + sum(i in OP)(x[i,j])
);

% (R4) Cada persona tiene exactamente una opinión al final
constraint sum(pf) = n;

% (R5) Presupuesto: costo total <= ct
%  Los solvers MIP aceptan violaciones de ~1e-7 en restricciones con números
%  reales: con ct = 1.4999999 y una jugada que cuesta 1.5, CBC y HiGHS la
%  aceptaban (pruebas/casos_borde/13 y 14). Por eso la restricción se escribe
%  en ENTEROS: n*cu[i,j] = costo[i,j]*(n + p[i]) + n*ce[j], y todo se escala
%  por 10^DEC. Así, un exceso de presupuesto vale al menos 1 unidad entera.
%  ct se redondea hacia abajo y los costos hacia arriba: nunca se acepta una
%  solución que supere ct, y con datos de hasta DEC decimales es exacto.
%  Límite: Gecode (el solver por defecto del MiniZinc IDE) solo acepta enteros
%  de 32 bits. Si n*10^DEC*ct o algún coeficiente no cabe (p.ej. Prueba31,
%  n = 1000), R5 se escribe en reales, como costo_total <= ct.
int: DEC = 3;                             % decimales de los datos (batería: 3)
int: ESC = pow(10, DEC);
% Redondeo que tolera el ruido de punto flotante (p.ej. 40.44*1000 = 40439.99...)
function int: arriba(float: a) = ceil(a - 1.0e-12 * max(1.0, abs(a)));
function int: abajo(float: a)  = floor(a + 1.0e-12 * max(1.0, abs(a)));
array[OP, OP] of int: costo_e = array2d(OP, OP, [ arriba(costo[i,j] * ESC) | i, j in OP ]);
array[OP] of int: ce_e = [ arriba(ce[j] * ESC) | j in OP ];
array[OP, OP] of int: cu_e =                          % = n * ESC * cu[i,j]
  array2d(OP, OP, [ costo_e[i,j] * (n + p[i]) + (if p[j] = 0 then n * ce_e[j] else 0 endif)
                  | i, j in OP ]);
int: ct_e = n * abajo(ct * ESC);             % = n * ESC * ct
int: MAX32 = 2147483646;                     % mayor entero que acepta Gecode
bool: R5_ENTERA = ct_e <= MAX32 /\ max(i, j in OP)(cu_e[i,j]) <= MAX32;

% Costo real (para mostrar)
var float: costo_total = sum(i, j in OP)(cu[i,j] * x[i,j]);

constraint if R5_ENTERA then sum(i, j in OP)(cu_e[i,j] * x[i,j]) <= ct_e
           else costo_total <= ct endif;

% (R6) Movimientos: mover i -> j cuenta |j - i| movimientos
var int: movs = sum(i, j in OP)(abs(j - i) * x[i,j]);
constraint movs <= MaxMovs;

% (R7) Se escoge exactamente una opinión de referencia
constraint sum(y) = 1;

% (R8) pol >= D_k para la opinión de referencia escogida (big-M)
constraint forall(k in OP)(
  pol >= sum(i in OP)(d[i,k] * pf[i]) - bigM * (1 - y[k])
);

% ----------------------------- Objetivo ------------------------------
solve minimize pol;

% ----------------------------- Salida --------------------------------
% Mediana "clásica" calculada sobre la solución final (solo para mostrar)
function float: valor_pos(array[OP] of int: q, int: r) =
  let { array[int] of int: ord = sort_by([i | i in OP], v);
        int: t = min([ s | s in 1..m where sum(u in 1..s)(q[ord[u]]) >= r ]) }
  in v[ord[t]];

function float: mediana(array[OP] of int: q) =
  if n mod 2 = 1 then valor_pos(q, (n + 1) div 2)
  else (valor_pos(q, n div 2) + valor_pos(q, n div 2 + 1)) / 2.0 endif;

output [
  "Polarizacion: ", show_float(0, 4, if fix(pol) <= 0.0 then 0.0 else fix(pol) endif), "\n",  % evita "-0.0000"
  "Costo: ", show_float(0, 4, fix(costo_total)), "\n",
  "Movimientos: ", show(fix(movs)), "\n",
  "Mediana: ", show_float(0, 4, mediana(fix(pf))), "\n",
  "Distribucion inicial: ", show(p), "\n",
  "Distribucion final: ", show(fix(pf)), "\n",
  "x = [|\n" ] ++
[ (if j = 1 then "  " else "" endif) ++ show(fix(x[i,j])) ++
  (if j < m then ", " elseif i < m then " |\n" else " |]\n" endif)
| i, j in OP ];
