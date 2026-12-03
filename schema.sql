create table if not exists observations (
  product text not null,
  series  text not null, -- 'price' is the retail price, the rest are costs
  date    date not null,
  value   double precision not null,
  primary key (product, series, date)
);

-- One set of forecasts per origin date. Old origins are kept, so the record of
-- what was predicted builds up as new prices come out.
create table if not exists forecasts (
  product text not null,
  origin  date not null,
  horizon smallint not null, -- months, or weeks for gas
  model   text not null,
  target  date not null,
  price   double precision not null,
  low     double precision not null,
  high    double precision not null,
  primary key (product, origin, horizon)
);

create table if not exists backtests (
  product text not null,
  origin  date not null,
  horizon smallint not null,
  model   text not null,
  target  date not null,
  price   double precision not null,
  actual  double precision not null,
  primary key (product, origin, horizon, model)
);
