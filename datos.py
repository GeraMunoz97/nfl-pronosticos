# Descarga solo la temporada actual; las pasadas se guardan una vez en cache/ y se reutilizan.
import nflreadpy as nfl, polars as pl, pandas as pd, gc, os
os.makedirs("cache",exist_ok=True)
sch=nfl.load_schedules(); sch.write_parquet("sched.parquet")
CUR=int(sch.filter(pl.col("spread_line").is_not_null())["season"].max())
cols=["game_id","season","week","posteam","defteam","play_type","epa","success","pass","rush","qb_dropback"]
def pbp_season(y):
    p=nfl.load_pbp([y])
    a=p.select([c for c in cols if c in p.columns]).filter(pl.col("play_type").is_in(["pass","run"])&pl.col("epa").is_not_null())
    b=p.filter(pl.col("qb_dropback")==1).select(["game_id","season","week","posteam","id","name","qb_epa"]); del p; gc.collect(); return a,b
def with_base(name,first,load,current):
    """name: archivo; first: primera temporada; load(lista)->DataFrame; current: DataFrame de la temporada actual"""
    path=f"cache/{name}_base.parquet"; base=pl.read_parquet(path) if os.path.exists(path) else None
    have=set(base["season"].unique().to_list()) if base is not None else set()
    vac=f"cache/{name}_vacias.txt"; skip={int(x) for x in open(vac).read().split()} if os.path.exists(vac) else set()
    miss=[y for y in range(first,CUR) if y not in have and y not in skip]
    if miss:
        add=load(miss); got=set(add["season"].unique().to_list()) if add.height else set()
        vacias=[y for y in miss if y not in got]
        if vacias: open(vac,"w").write(" ".join(str(y) for y in sorted(skip|set(vacias))))
        if add.height: base=add if base is None else pl.concat([base,add],how="diagonal_relaxed"); base.write_parquet(path)
        print(name,"cache +",sorted(got),"sin datos:",vacias)
    return pl.concat([base,current],how="diagonal_relaxed") if base is not None else current
a,b=pbp_season(CUR)
def load_pbp(ys):
    pa=[];pb=[]
    for y in ys: x,z=pbp_season(y); pa.append(x); pb.append(z)
    return pl.concat(pa),pl.concat(pb)
_pb={}
def lp(ys): x,z=load_pbp(ys); _pb["qb"]=z; return x
with_base("pbp",2012,lp,a).write_parquet("pbp.parquet")
with_base("qb_plays",2012,lambda ys:_pb["qb"] if "qb" in _pb else load_pbp(ys)[1],b).write_parquet("qb_plays.parquet")
with_base("inj",2012,lambda ys:nfl.load_injuries(ys),nfl.load_injuries([CUR])).write_parquet("inj.parquet")
with_base("snaps",2012,lambda ys:nfl.load_snap_counts(ys),nfl.load_snap_counts([CUR])).write_parquet("snaps.parquet")
with_base("pstats",2021,lambda ys:nfl.load_player_stats(ys),nfl.load_player_stats([CUR])).write_parquet("pstats.parquet")
P=nfl.load_players(); P.select(["gsis_id","pfr_id"]).write_parquet("players.parquet")
P.select(["gsis_id","display_name","draft_year","draft_round","draft_pick","position"]).write_parquet("players_draft.parquet")
open("cache/season.txt","w").write(str(CUR)); print("datos ok, temporada",CUR)
