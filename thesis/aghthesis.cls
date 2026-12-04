%% ============================================================================
%% aghthesis.cls -- klasa pracy dyplomowej (projekt inżynierski / praca
%% magisterska) dla Wydziału Informatyki, Elektroniki i Telekomunikacji AGH.
%%
%% Strona tytułowa odwzorowuje oficjalny wzór wydziału:
%%   https://iet.agh.edu.pl/egzamin-dyplomowy/  ("Strona tytułowa I/II stopień")
%%
%% Inspiracje: aghdpl (P. Kłeczek, G.J. Nalepa, M. Szpyrka),
%%             agh_latex_template (P. Jurkiewicz), agh-wi (S. Polak).
%%
%% Opcje klasy (key=value):
%%   language=pl|en      język pracy (domyślnie pl)
%%   degree=inz|mgr      inz -> "Projekt dyplomowy", mgr -> "Praca dyplomowa"
%%   fontsize=10pt|11pt|12pt  (domyślnie 12pt)
%%   print               wersja do druku dwustronnego (twoside, margines na
%%                       oprawę, rozdziały od strony nieparzystej)
%%   final               nieusunięte \TODO{} przerywają kompilację
%% Pozostałe opcje są przekazywane do klasy report.
%%
%% Kompilacja: pdfLaTeX (zalecany) lub LuaLaTeX + biber.
%% ============================================================================
\NeedsTeXFormat{LaTeX2e}
\ProvidesClass{aghthesis}[2026/12/04 v1.0 Praca dyplomowa AGH WIEiT]

% ---------------------------------------------------------------------------
% Opcje
% ---------------------------------------------------------------------------
\RequirePackage{kvoptions}
\SetupKeyvalOptions{family=agh,prefix=agh@}
\DeclareStringOption[pl]{language}
\DeclareStringOption[inz]{degree}
\DeclareStringOption[12pt]{fontsize}
\DeclareBoolOption{print}
\DeclareBoolOption{final}
\DeclareDefaultOption{\PassOptionsToClass{\CurrentOption}{report}}
\ProcessKeyvalOptions*

\ifagh@print
  \edef\agh@load{\noexpand\LoadClass[a4paper,\agh@fontsize,twoside,openright]{report}}
\else
  \edef\agh@load{\noexpand\LoadClass[a4paper,\agh@fontsize,oneside,openany]{report}}
\fi
\agh@load

\newif\ifagh@en
\def\agh@tmp@pl{pl}\def\agh@tmp@en{en}
\ifx\agh@language\agh@tmp@en \agh@entrue
\else\ifx\agh@language\agh@tmp@pl \agh@enfalse
\else \ClassError{aghthesis}{Nieznany jezyk: \agh@language}{Dozwolone: language=pl lub language=en}
\fi\fi

\def\agh@tmp@inz{inz}\def\agh@tmp@mgr{mgr}
\ifx\agh@degree\agh@tmp@inz \def\agh@thesistype{Projekt dyplomowy}
\else\ifx\agh@degree\agh@tmp@mgr \def\agh@thesistype{Praca dyplomowa}
\else \ClassError{aghthesis}{Nieznany stopien: \agh@degree}{Dozwolone: degree=inz lub degree=mgr}
\fi\fi

% ---------------------------------------------------------------------------
% Kodowanie, fonty, język
% ---------------------------------------------------------------------------
\RequirePackage{iftex}
\RequirePackage{mathtools}               % ładuje amsmath
\ifPDFTeX
  \RequirePackage[T1]{fontenc}
  \RequirePackage[utf8]{inputenc}
  \RequirePackage{newtxtext}               % Times (jak w oficjalnym wzorze)
  \RequirePackage{newtxmath}
  \RequirePackage[varqu,varl,scaled=0.95]{zi4} % Inconsolata do kodu
\else
  \RequirePackage{unicode-math}
  \setmainfont{TeX Gyre Termes}
  \setsansfont{TeX Gyre Heros}
  \setmathfont{TeX Gyre Termes Math}
\fi

\ifagh@en
  \RequirePackage[polish,main=english]{babel}
\else
  \RequirePackage[english,main=polish]{babel}
  \RequirePackage{indentfirst}             % w polskiej typografii wcina się też 1. akapit
\fi
\RequirePackage[autostyle]{csquotes}
\RequirePackage{microtype}

% ---------------------------------------------------------------------------
% Układ strony
% ---------------------------------------------------------------------------
\RequirePackage{geometry}
\geometry{top=25mm, bottom=25mm, inner=25mm, outer=25mm,
          headheight=15pt, headsep=8mm, footskip=12mm}
\ifagh@print \geometry{bindingoffset=10mm} \fi

\RequirePackage{setspace}
\setstretch{1.25}                          % interlinia (zmień w main.tex, jeśli promotor chce 1.5)

\widowpenalty=10000
\clubpenalty=10000
\brokenpenalty=10000
\raggedbottom

% Puste strony wstawiane przez \cleardoublepage bez nagłówków/stopek.
\renewcommand\cleardoublepage{\clearpage\if@twoside\ifodd\c@page\else
  \hbox{}\thispagestyle{empty}\newpage\if@twocolumn\hbox{}\newpage\fi\fi\fi}

% ---------------------------------------------------------------------------
% Nagłówki i stopki
% ---------------------------------------------------------------------------
\RequirePackage{fancyhdr}
\pagestyle{fancy}
\fancyhf{}
\renewcommand\chaptermark[1]{\markboth{\thechapter.\ #1}{\thechapter.\ #1}}
\renewcommand\sectionmark[1]{\markright{\thesection.\ #1}}
\ifagh@print
  \fancyhead[LE]{\small\slshape\nouppercase{\leftmark}}
  \fancyhead[RO]{\small\slshape\nouppercase{\rightmark}}
  \fancyfoot[LE,RO]{\thepage}
\else
  \fancyhead[R]{\small\slshape\nouppercase{\leftmark}}
  \fancyfoot[C]{\thepage}
\fi
\renewcommand\headrulewidth{0.4pt}
\fancypagestyle{plain}{%
  \fancyhf{}%
  \ifagh@print\fancyfoot[LE,RO]{\thepage}\else\fancyfoot[C]{\thepage}\fi
  \renewcommand\headrulewidth{0pt}}

% ---------------------------------------------------------------------------
% Tytuły rozdziałów i podrozdziałów
% ---------------------------------------------------------------------------
\RequirePackage{titlesec}
\titleformat{\chapter}[block]{\normalfont\bfseries\LARGE\raggedright}{\thechapter.}{0.6em}{}
\titlespacing*{\chapter}{0pt}{0pt}{12mm}
\titleformat{\section}{\normalfont\bfseries\Large\raggedright}{\thesection.}{0.6em}{}
\titlespacing*{\section}{0pt}{6mm plus 2mm minus 1mm}{3mm plus 1mm}
\titleformat{\subsection}{\normalfont\bfseries\large\raggedright}{\thesubsection.}{0.6em}{}
\titlespacing*{\subsection}{0pt}{5mm plus 1mm minus 1mm}{2mm plus 1mm}
\titleformat{\subsubsection}{\normalfont\bfseries\normalsize\raggedright}{\thesubsubsection.}{0.6em}{}
\titlespacing*{\subsubsection}{0pt}{4mm plus 1mm minus 1mm}{1.5mm}
\setcounter{secnumdepth}{3}
\setcounter{tocdepth}{2}

% Dodatki: "Dodatek A. Tytuł"
\g@addto@macro\appendix{%
  \titleformat{\chapter}[block]{\normalfont\bfseries\LARGE\raggedright}%
    {\appendixname~\thechapter.}{0.6em}{}}

% Spisy rysunków/tabel w spisie treści (bibliografię dodaje biblatex: heading=bibintoc).
\RequirePackage[nottoc,notbib]{tocbibind}

% ---------------------------------------------------------------------------
% Matematyka, liczby, jednostki
% ---------------------------------------------------------------------------
\RequirePackage{siunitx}
\ifagh@en\else
  \sisetup{output-decimal-marker={,}, group-separator={\,}, exponent-product=\cdot}
\fi
\sisetup{per-mode=symbol}
\ifagh@en\else
  \sisetup{list-final-separator={ i }, list-pair-separator={ i }, range-phrase={\,--\,}}
\fi

% ---------------------------------------------------------------------------
% Grafika, tabele, listy, podpisy
% ---------------------------------------------------------------------------
\RequirePackage{graphicx}
\graphicspath{{figures/}}
\RequirePackage[table]{xcolor}
\RequirePackage{booktabs}
\RequirePackage{tabularx}
\RequirePackage{multirow}
\RequirePackage{array}
\RequirePackage{float}

\RequirePackage[font=small, labelfont=bf, labelsep=period, skip=6pt]{caption}
\RequirePackage{subcaption}
\captionsetup[table]{position=top}
\ifagh@en
  \captionsetup[figure]{name=Fig.}
\else
  \captionsetup[figure]{name=Rys.}
\fi

\RequirePackage{enumitem}
\setlist[itemize,1]{label=--}
\setlist{itemsep=0.2em, topsep=0.4em}

% ---------------------------------------------------------------------------
% Listingi kodu
% ---------------------------------------------------------------------------
\RequirePackage{listings}
\lstset{
  basicstyle=\ttfamily\footnotesize\linespread{1.0}\selectfont,
  keywordstyle=\bfseries\color{blue!60!black},
  commentstyle=\itshape\color{black!55},
  stringstyle=\color{red!50!black},
  numbers=left, numberstyle=\tiny\color{black!50}, numbersep=8pt,
  frame=lines, framesep=4pt, xleftmargin=16pt,
  breaklines=true, breakatwhitespace=true, showstringspaces=false,
  tabsize=4, columns=fullflexible, keepspaces=true,
  captionpos=t, upquote=true,
  extendedchars=true,
}
\ifPDFTeX
  \lstset{literate=
    {ą}{{\k{a}}}1 {ć}{{\'c}}1 {ę}{{\k{e}}}1 {ł}{{\l{}}}1 {ń}{{\'n}}1
    {ó}{{\'o}}1 {ś}{{\'s}}1 {ź}{{\'z}}1 {ż}{{\.z}}1
    {Ą}{{\k{A}}}1 {Ć}{{\'C}}1 {Ę}{{\k{E}}}1 {Ł}{{\L{}}}1 {Ń}{{\'N}}1
    {Ó}{{\'O}}1 {Ś}{{\'S}}1 {Ź}{{\'Z}}1 {Ż}{{\.Z}}1
    {°}{{\textdegree}}1 {–}{{--}}1 {—}{{---}}1}
\fi
\ifagh@en\else
  \AtBeginDocument{%
    \renewcommand\lstlistingname{Listing}%
    \renewcommand\lstlistlistingname{Spis listingów}}
\fi

% ---------------------------------------------------------------------------
% Bibliografia (biblatex + biber)
% ---------------------------------------------------------------------------
\RequirePackage[
  backend=biber,
  style=numeric-comp,
  sorting=none,          % kolejność wg pierwszego cytowania
  language=autobib,      % opis pozycji w jej języku (pole langid), zgodnie z normą
  autolang=other,
  maxbibnames=4, minbibnames=3,
  maxcitenames=2,
  giveninits=true,
  urldate=long,
  doi=true, isbn=false, url=true,
]{biblatex}
\DeclareFieldFormat{urldate}{\mkbibparens{\bibstring{urlseen}\addcolon\space#1}}

% ---------------------------------------------------------------------------
% Pozostałe
% ---------------------------------------------------------------------------
\RequirePackage{url}
\urlstyle{same}

% Znacznik niedokończonych fragmentów. Z opcją `final` przerywa kompilację.
\ifagh@final
  \newcommand\TODO[1]{\ClassError{aghthesis}{Pozostal \string\TODO: #1}{Usun przed oddaniem pracy.}}
\else
  \newcommand\TODO[1]{{\color{red!75!black}\textbf{[TODO:} #1\textbf{]}}}
\fi

% ---------------------------------------------------------------------------
% Metadane i strona tytułowa
% ---------------------------------------------------------------------------
\def\agh@titlePL{\TODO{\string\titlePL}}
\def\agh@titleEN{\TODO{\string\titleEN}}
\def\agh@supervisor{\TODO{\string\supervisor}}
\def\agh@degreeprogramme{\TODO{\string\degreeprogramme}}
\def\agh@faculty{Wydział Informatyki, Elektroniki i Telekomunikacji}
\def\agh@institute{}
\def\agh@city{Kraków}
\edef\agh@year{\the\year}

\newcommand\titlePL[1]{\def\agh@titlePL{#1}}
\newcommand\titleEN[1]{\def\agh@titleEN{#1}}
\newcommand\supervisor[1]{\def\agh@supervisor{#1}}
\newcommand\degreeprogramme[1]{\def\agh@degreeprogramme{#1}}
\newcommand\faculty[1]{\def\agh@faculty{#1}}
\newcommand\institute[1]{\def\agh@institute{#1}}   % "Instytut ..." lub "Katedra ..."
\newcommand\city[1]{\def\agh@city{#1}}
\newcommand\thesisyear[1]{\def\agh@year{#1}}
\newcommand\thesistype[1]{\def\agh@thesistype{#1}} % nadpisanie "Projekt dyplomowy"

\renewcommand\maketitle{%
  \begin{titlepage}
    \fontsize{11}{14}\selectfont
    \centering
    \includegraphics[width=85mm]{agh-logo}\par
    \vspace{10mm}
    {\bfseries\MakeUppercase{\agh@faculty}\par}
    \ifx\agh@institute\@empty\else
      \vspace{4mm}{\MakeUppercase{\agh@institute}\par}%
    \fi
    \vspace{25mm}
    {\fontsize{18}{22}\selectfont\agh@thesistype\par}
    \vspace{12mm}
    {\fontsize{16}{21}\selectfont\itshape
      \ifagh@en
        \foreignlanguage{english}{\agh@titleEN}\par\vspace{4mm}%
        \foreignlanguage{polish}{\agh@titlePL}\par
      \else
        \foreignlanguage{polish}{\agh@titlePL}\par\vspace{4mm}%
        \foreignlanguage{english}{\agh@titleEN}\par
      \fi}
    \vfill
    {\raggedright
     \begin{tabular}{@{}p{38mm}@{}l@{}}
       Autor: & \textit{\@author}\\[1mm]
       Kierunek studiów: & \textit{\agh@degreeprogramme}\\[1mm]
       Opiekun pracy: & \textit{\agh@supervisor}
     \end{tabular}\par}
    \vspace{20mm}
    \agh@city, \agh@year\par
  \end{titlepage}
  \cleardoublepage
  \setcounter{page}{2}%
  \ifagh@print\setcounter{page}{3}\fi}

% ---------------------------------------------------------------------------
% Elementy części wstępnej
% ---------------------------------------------------------------------------
% Rozdział nienumerowany, widoczny w spisie treści i w nagłówku.
\newcommand\unnumberedchapter[1]{%
  \cleardoublepage\phantomsection
  \addcontentsline{toc}{chapter}{#1}%
  \chapter*{#1}\markboth{#1}{#1}}

% Streszczenie / Abstract -- argument: słowa kluczowe.
\newenvironment{abstractPL}[1]
  {\def\agh@kw{#1}\chapter*{Streszczenie}\markboth{Streszczenie}{Streszczenie}%
   \begin{otherlanguage}{polish}}
  {\par\vspace{1.5em}\noindent\textbf{Słowa kluczowe:} \agh@kw\end{otherlanguage}\cleardoublepage}
\newenvironment{abstractEN}[1]
  {\def\agh@kw{#1}\chapter*{Abstract}\markboth{Abstract}{Abstract}%
   \begin{otherlanguage}{english}}
  {\par\vspace{1.5em}\noindent\textbf{Keywords:} \agh@kw\end{otherlanguage}\cleardoublepage}

% Podziękowania (opcjonalne) -- prawy dolny róg strony.
\newenvironment{acknowledgements}
  {\cleardoublepage\thispagestyle{empty}\null\vfill
   \begin{flushright}\begin{minipage}{0.6\textwidth}\itshape}
  {\end{minipage}\end{flushright}\vspace*{20mm}\cleardoublepage}

% Wykaz skrótów: \abbrev{LoRa}{Long Range}
\newenvironment{abbreviations}
  {\unnumberedchapter{\ifagh@en List of abbreviations\else Wykaz skrótów i oznaczeń\fi}%
   \begin{description}[style=multiline,leftmargin=7.5em,itemsep=0.1em,
                       font=\normalfont\bfseries]}
  {\end{description}}
\newcommand\abbrev[2]{\item[#1] #2}

% ---------------------------------------------------------------------------
% hyperref -- na końcu
% ---------------------------------------------------------------------------
\RequirePackage[unicode,hidelinks]{hyperref}
\RequirePackage{bookmark}
\AtBeginDocument{\hypersetup{
  pdftitle={\ifagh@en\agh@titleEN\else\agh@titlePL\fi},
  pdfauthor={\@author},
  pdfsubject={\agh@thesistype, AGH, \agh@faculty},
  pdflang={\ifagh@en en\else pl\fi}}}

\endinput
