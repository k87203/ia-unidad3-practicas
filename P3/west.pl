:- encoding(utf8).
% Práctica 3 · Parte B · Caso del coronel West en Prolog
% Equipo: Diego Rubén Rosas Bautista + Yair Reyes García
% Recuerda: en Prolog las variables empiezan con MAYÚSCULA y las constantes con minúscula.

% Es un crimen que un estadounidense venda armas a naciones hostiles.
criminal(X) :- americano(X), arma(Y), vende(X, Y, Z), hostil(Z).

% Todos los misiles de Nono se los vendió West.
vende(west, X, nono) :- misil(X), posee(nono, X).

% Los misiles son armas.
arma(X) :- misil(X).

% Un enemigo de América es hostil.
hostil(X) :- enemigo(X, america).

% Hechos
posee(nono, m1).
misil(m1).
americano(west).
enemigo(nono, america).

% Consultas:
%   ?- criminal(Q).            -> Q = west
%   ?- trace, criminal(west).  -> traza paso a paso (búsqueda en profundidad)
