:- encoding(utf8).
% Práctica 3 · Parte C · Recursión por la izquierda (conexión con la Unidad 2)
% Equipo: Diego Rubén Rosas Bautista + Yair Reyes García

progenitor(abuela, a).
progenitor(a, b).
progenitor(b, c).

% Versión 1 (recursiva por la izquierda): CICLA
% La primera submeta vuelve a ser ancestro/2 con variables nuevas, así que la
% búsqueda en profundidad baja sin fin y nunca llega a progenitor/2.
ancestro(X, Y) :- ancestro(X, Z), progenitor(Z, Y).
ancestro(X, Y) :- progenitor(X, Y).

% Versión 2 (corregida): caso base primero y la llamada recursiva al final
ancestro2(X, Y) :- progenitor(X, Y).
ancestro2(X, Y) :- progenitor(X, Z), ancestro2(Z, Y).

% Consultas:
%   ?- ancestro(A, b).    -> ERROR: Stack limit exceeded
%   ?- ancestro2(A, b).   -> A = a ; A = abuela
