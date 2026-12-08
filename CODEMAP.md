# Pulse — Code-Karte (automatisch erzeugt)

Erzeugt mit `python tools/codemap.py`. Zeilennummern gelten genau für diesen Stand — nach jeder Änderung neu erzeugen.

So benutzen: Erst hier die Stelle suchen, dann gezielt lesen (`grep -n`, `sed -n 'A,Bp'`). Ganze Dateien nicht komplett lesen.

## app.py — 13.079 Zeilen · APP_VERSION 5.37
Streamlit-Oberfläche: Seiten, Panels, Bots, Login, Profil, Browser-Sicherung
Seiten (main): Markets → render_piyasalar · Valuation → render_value · Long Term → render_longterm · Short Term → render_short · Demo → render_demo · Backtest → render_backtest · Forex & News → render_forex
- L1 Anfang: _mod_versions():77 · _reload_lock():84 · _stale_opt():89
- L130 Ayarlar (Streamlit Secrets / ortam değişkenleri) → backend + veri katmanı: _sec():132 · _boot_config():145 · _monitor_boot():179
- L187 Tasarım sabitleri
- L235 Streamlit sürüm uyumluluğu (use_container_width → width="stretch"): _wkw():240 · _light_fig():252 · _time_x():266 · _smooth_pan():284 · plot():304 · picked_x():317 · table():332 · button():336 · toggle():340 · lmap():367 · H():372
- L381 Kalıcı durum (link tıklamalarında kaybolmasın) + query param: _store():387 · _qp():440 · _pl_v514():464 · _profile_of_session():482 · _profile_load():513 · _save_state():553 · link():648 · _consume():654 · anchor():675 · reorder_merge():682 · apply_move():694 · move_item():715
- L777 Biçim yardımcıları: safe_url():779 · esc():784 · tr():789 · pct():799 · chg():809 · ext_html():820 · ext_text():826 · ext_row():831 · px_when():836 · pdec():850 · money():860 · big():868 · col():881 · _av_ini():888 · avatar():893 · svg_spark():917 · src_chip():932 · badge():940 · seg():944 · step_head():969
- L975 Stil
- L2006 Grafikler: _layout():2008 · _rangebreaks():2018 · handle_chart_event():2048 · apply_pending_tf():2076 · render_big_chart():2085 · candle_label():2114 · price_chart():2122 · compute_tech():2155 · gauge():2181 · pivots():2196
- L2205 Üst bar + arama: render_search():2233 · theme_vars():2361 · theme_css():2375 · panel():2393 · notes_body():2399 · _notify_save():2431 · notify_settings():2446 · notify_pull():2536 · _pulse_live_impl():2573 · account_body():2586 · render_sidebar():2637 · render_header():2664 · health_panel():2690
- L2707 BÖLÜM: PİYASALAR: range_controls():2709 · period_stats():2724
- L2739 v4.0 — Bilanço (earnings): şirket özetindeki kart + haftalık takvim: _eday():2745 · _est_snapshot():2752 · earnings_card():2760 · _ecal_item():2863 · _ecal_slot():2894 · render_earnings_week():2906 · _next_earn_txt():2973 · render_chart_panel():2987 · grade_color():3074 · _grade_cached():3088 · _toggle_ind():3092 · render_tech():3097 · render_sr():3189 · news_link():3222 · news_rows():3231
- L3254 v4.8 — izleme listelerinde özel sıralama (sürükle-bırak + ↑ / ↓), kalıcı: av_parts():3256 · list_event():3272 · _wl_set():3283 · watch_list_ui():3292 · _wl_resolve():3329 · _wl_pick():3352 · _wl_label():3368 · render_watchlist_compact():3373 · squarify():3423 · html_treemap():3466 · heat_color():3488 · render_sector_block():3493 · render_sector_map():3511 · _mv_cap_txt():3545 · render_movers():3551 · _toggle_wc():3626 · _world_clock_body():3631 · render_world_clock_block():3651 · _macro_fallback():3672 · _macro_section():3690 · _econ_section():3732 · _econ_mp():3755 · _econ_render():3762 · _econ_poll_impl():3779 · render_piyasalar():3803
- L3868 BÖLÜM: DEĞER ANALİZİ: _fill_self_vals():3870 · value_bundle():3920 · vp_state():4030 · vp_kwargs():4111 · build_path():4141 · _vg_changed():4154 · _vg_reset():4170 · render_basis():4180 · value_cfg():4212 · _model_kwargs():4319 · fin_bar_chart():4323 · rgba():4341 · _clean():4349 · bar_fig():4353 · line_fig():4384 · eps_proj_fig():4404 · peer_scatter():4434 · fair_path_chart():4475 · quarter_bar_fig():4557 · _src_badge():4583 · render_quarters():4595 · _cell():4700 · _nm():4720 · _vmark():4725 · render_value():4736 · render_value_head():4773 · _qv():4842
- L4854 v4.1 çeyrek sonuçları (çok yıllı grafik): quarter_rows():4865 · quarters_fig():4871 · _fy_tag():4925 · render_fund_quarters():4930 · _quarter_table():4989 · render_analyst_panel():5047 · _an_rating():5074 · _an_gauge():5082 · _an_chip():5106 · _an_cards():5113
- L5223 v4.2 Fundamentals: çeyrek detayı (drill-down): _fd_key():5254 · _fd_close():5258 · _fd_year_cb():5268 · _fd_cat_cb():5278 · _fd_chg():5284 · fd_fig():5296 · render_fund_drill():5343 · render_value_fundamentals():5493 · _sc_chg():5558 · _fund_rest():5564 · fmt_count():5609 · _fy_label():5622 · render_revenue_mix():5629
- L5723 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) · Short Interest (FINRA): _lt_colors():5728 · _ms():5741 · _rnd():5749 · render_lt_semis():5757 · _si_options():5786 · _si_label():5796 · _si_fmt_sh():5801 · si_data():5809 · render_lt_short():5837 · render_lt_vix():5900 · _quote_box():5914 · render_lt_quote():5922 · render_longterm():5932
- L5987 BÖLÜM: SHORT TERM (Swing & Kısa Vade): run_scan():5990 · get_regime():6003 · _flt_reset():6014 · cond_editor():6023 · render_filter_editor():6048
- L6079 kayıtlı filtreler: flt_snapshot():6080 · apply_pending_filter():6087 · render_saved_filters():6107 · _seed_journal():6168 · opp_chart():6181
- L6201 YAPAY ZEKA TRADE FIRSATLARI: _pl():6221 · _plf():6225 · st_overlay():6230 · _bar_date():6312 · render_flow_box():6319 · _sbar():6396 · render_market_pulse():6402 · render_sentiment_box():6475 · _pulse_section():6585 · strat_legend():6595 · render_st_focus():6617 · state_style():6695 · ai_token():6712 · run_ai_scan():6719 · run_strat_scan():6792 · run_ichi_scan():6824 · ai_chart():6860 · push_notes():6887 · strat_steps_html():6928 · conf_checks_html():6939 · render_ai_opps():6964 · _live_pc():7158 · _side_chip():7166 · _side_cell():7177 · render_ai_detail():7182
- L7275 v4.3 — Demo hesabı (kâğıt işlem) + otomatik işlem botları: _me():7286 · toast_later():7291 · flush_toasts():7296 · orders_check():7301 · _demo_sig():7317 · _orders_live_impl():7326 · demo_state():7353 · demo_resolve():7363 · demo_order():7383 · demo_limit():7436 · _log_col():7448 · _demo_actions():7454 · alloc_html():7520 · bot_profit_fig():7537 · _bot_when():7561 · _bots_body():7568 · render_bots_section():7713 · render_demo():7725 · px_step():7735 · result_line():7749 · sltp_inputs():7760 · _next_tp():7820 · orders_editor():7826 · _acct_opt():7872 · _demo_acc_cb():7876 · render_demo_accounts():7883 · _demo_create_form():7911 · _demo_manage():7938 · rc_resolve():8011 · rc_options():8030 · _san():8039 · _is_frac():8043 · risk_size():8048 · render_risk_calc():8071 · breach_html():8188 · _guard_keys():8204 · _guard_cb():8209 · pl_b():8222 · render_risk_panel():8235 · render_pending():8324 · _render_demo_body():8400
- L8734 v5.8 — ÇOKLU İNDİKATÖR UYUMSUZLUĞU · PAIR LAB · MOMENTUM ROTASYONU: div_params():8740 · div_settings_ui():8751 · div_guide_html():8806 · div_breakdown_html():8823 · _yf_period():8858
- L8864 Pair Lab: pl_cfg():8871 · pl_pairs():8878 · run_pair_lab():8891 · run_pair_detail():8918 · _pl_token():8930 · _pl_run_cb():8934 · _pl_to_bot_cb():8941 · _pl_kpi_row():8948 · render_pair_lab():8969 · render_pair_detail():9117
- L9195 Momentum rotation: ro_cfg():9200 · ro_universe():9209 · run_rotation():9216 · _ro_to_bot_cb():9233 · render_rotation():9238 · _worker_chip():9382 · _bot_uni_txt():9394 · _bot_size_txt():9401 · _bot_extra_html():9409 · _bot_auto_name():9467 · _bot_size_box():9478 · _flt_card():9486 · render_bot_form():9501 · _bot_form_special():9601 · _bot_add():9671 · render_short():9682 · render_own_filter():9704 · render_journal():9902
- L9957 BÖLÜM: BACKTEST (Strateji Laboratuvarı): bt_symbol():9962 · _bt_quick_pick():9971 · _data_token():9977 · bt_cfg():9985 · _bt_xmin():10003 · _bt_reset():10009 · _bt_load():10019 · run_backtest():10052 · _bt_custom_rules():10073 · _bt_strategy_rules():10147 · _bt_strat_cb():10259 · _ichi_preset_cb():10266 · _bt_settings():10281 · _kpi():10340 · _bt_results():10345 · render_backtest():10589
- L10627 BÖLÜM: FOREX & HABERLER: _cal_sync():10632 · _cal_set():10636 · cal_currency_picker():10642 · render_calendar():10668 · render_forex():10743
- L10877 AKIŞ
- L10880 GİRİŞ EKRANI (Pulse — App Entry tasarımı) · şimdilik her e-posta / şifre kabul edilir: _ecss():10896 · _entry_bg():10955 · _pw_norm():10978 · _pw_hash():10982 · _pw_check_raw():10988 · _pw_check():10999 · _same():11013 · _norm_email():11017 · _rec():11021 · _users_of():11027 · auth_store():11039 · auth_load():11070 · auth_user():11079 · _auth_write():11085 · auth_upsert():11105 · auth_remove():11127 · auth_save():11134 · owner_key():11139 · _temp_password():11147 · secrets_snippet():11151 · _auth_guard():11163 · _auth_locked():11168 · _auth_fail():11179 · _client_tag():11183 · auth_valid():11193 · is_owner():11214 · _sign_in():11218 · _auth_header():11276 · _auth_msg():11283 · _set_mode():11289 · _btn_link():11296 · _mask_email():11300 · _send_code():11305 · _where_hint():11326 · render_auth():11337 · _render_reset():11472 · _mail_temp_pw():11602 · users_admin():11616 · setup_status():11668 · imprint_html():11720 · render_footer():11758
- L11796 v5.12 — Dauerhaft speichern: Server (+ GitHub-Datenspeicher) und Browser-Sicherung: _vault_ns():11801 · _vault_when():11805 · _vault_sum_txt():11813 · _vault_check():11819 · browser_vault():11854 · render_vault_prompt():11895 · storage_line_html():11930 · main():11997 · _mon():12035 · vtype_choice():12042 · checks_html():12061 · cycle_fig():12073 · yield_fig():12103 · debt_fig():12150 · timing_html():12168 · fair_value_html():12207 · _divst_live():12252 · _div_card():12280 · render_value_model():12295 · render_model_drivers():12398 · render_value_future():12478 · parse_peers():12747 · render_peer_editor():12756 · _quote_card():12795 · render_value_peers():12804 · render_value_cycle():12924 · render_value_quality():13024

## backend.py — 3.314 Zeilen · BACKEND_VERSION 5.37
Speicher (lokal / GitHub [pulse_store]), Logins, Profile, Demo-Konten, Bots, Monitor, Mails
- L1 Anfang: _flock():58 · _FileLock [class]:83 · configure():122
- L132 1) Kalıcı depo: store_mode():138 · store_status():143 · _gh():149 · _local_path():160 · _local_read():164 · _local_mtime():172 · _local_write():181 · _kv_load():197 · kv_get():234 · kv_loaded():249 · _gh_put():258 · _push_one():284 · kv_put():308 · kv_flush():333 · kv_flush_async():343
- L355 2) E-posta (SMTP · Gmail uygulama şifresi): mail_ready():357 · send_mail():362 · otp_issue():399 · otp_cancel():415 · otp_check():420
- L439 3) Push (ntfy): new_topic():441 · push_server():445 · send_push():449
- L470 Kullanıcı profilleri (izleme listesi, alarmlar, bildirim ayarları …): notify_prefs():477 · profiles():487 · profile_get():491 · profile_put():495 · profile_remove():510
- L518 v5.13 — Short-Interest-Verlauf dauerhaft (Long Term): si_merge():528
- L575 Bildirim kutusu + gönderim: _state():581 · _state_save():589 · _inbox_box():595 · inbox_since():603 · deliver():608 · notify_once():647
- L658 4) İzleyici: _fmt():665 · _money():672 · alert_hit():687 · check_prices():708 · earnings_summary():739 · check_earnings():772 · check_macro():842 · _engine():890 · inst_ccy():895 · fx_mult():911 · demo_new():926 · demo_clean_name():935 · _demo_all():941 · _demo_user():946 · _bot_v514():981 · _bot_v515():1007 · demo_user():1019
- L1024 v5.12 — Browser-Sicherung (localStorage): server_blank():1034 · _acct_pristine():1043 · demo_blankish():1052 · backup_weight():1063 · profile_weight():1072 · user_gen():1079 · _server_copy():1085 · _backup_trim():1095 · backup_blob():1105 · _email_h():1121 · backup_summary():1125 · server_summary():1134 · backup_check():1140 · backup_restore():1172 · demo_accounts():1194 · _demo_save_user():1208 · demo_get():1218 · demo_put():1224 · demo_edit():1239 · _name_taken():1249 · demo_create():1254 · demo_switch():1275 · demo_rename():1287 · demo_delete():1302 · demo_reset():1320 · pos_orders():1342 · demo_set_orders():1349 · _apply_plan():1408 · demo_trade():1423 · demo_value():1500 · demo_stats():1545 · demo_open_risk():1558 · guard_default():1577 · guard_cfg():1582 · guard_limit():1604 · guard_period_start():1612 · guard_status():1619 · guard_locked():1642 · guard_eval():1647 · guard_check():1675 · guard_set():1685 · pend_list():1738 · pend_syms():1742 · pend_add():1746 · pend_reserved():1802 · pend_free():1808 · pend_cancel():1813 · pend_hit():1825 · pend_check():1835 · sym_market():1906 · market_label():1919 · _fut_open():1923 · _day_hours():1937 · market_open():1949 · market_next_open():1962 · market_status():1988 · _eq_point():2003 · bot_new():2012 · rot_month():2053 · rot_due():2057 · bot_stats():2062 · us_session_open():2076 · _bars15():2081 · _real():2105
- L2109 v5.12 — Ichimoku-Stage + bestes Paar automatisch: ichi_auto_pick():2116 · _pairs_rank():2154 · pairs_auto_list():2183 · bots_collect():2208 · _bot_used():2456 · bots_apply():2469 · _leg_trade():2613 · _pairs_apply():2627 · _rot_apply():2754 · _exit_reason():2833 · trail_spec():2853 · has_orders():2864 · apply_exits():2871 · _live_hit():2924 · orders_tick():2960 · _run_hooks():3033 · bots_tick():3044 · _bots_tick_acct():3059 · check_buzz():3141 · monitor_tick():3181 · worker_beat():3218 · worker_info():3227 · run_worker():3234 · _loop():3266 · start_monitor():3294 · monitor_status():3308

## engine.py — 10.084 Zeilen · ENGINE_VERSION 5.37
Rechnen: Indikatoren, Muster, Strategien, Bot-Regeln, Backtests, Bewertung, Long-Term-Daten
- L29 Biçim yardımcısı (Türkçe sayı): fmt_num():31 · _last():48 · _ok():56
- L61 Temel indikatör serileri: sma():63 · ema():68 · rsi():73 · stoch_k():82 · williams_r():89 · cci():96 · mfi():104 · macd():114 · atr():120 · boll_pctb():128 · relvol():135 · pct_ret():140 · _bench_rs():144 · _const():152 · find_indicators():236 · fmt_ind_value():264
- L280 KOŞUL MOTORU: suggested_condition():312 · normalize_conds():317 · cond_text():342 · needed():347 · compute_series():356 · _rhs():369 · eval_series():375 · eval_last():398
- L424 SWING TARAYICI: classify_setup():431 · trade_levels():449 · _score():478 · scan():488
- L530 PİYASA REJİMİ: market_regime():532 · _extra_need():584 · describe():593 · _bt_finish():622 · backtest():671 · wavetrend():802 · nadaraya_watson():812 · pivot_points():832 · divergences():856 · ranked_sr_zones():892 · bollinger():950 · stoch():958 · adx():968 · supertrend():982 · vidya():1009 · volatility_stop():1050 · obv():1078
- L1085 Formasyon tespiti — klasik grafik formasyonları: _slope():1087 · chart_patterns():1096 · _f():1194 · _g_momentum():1198 · _g_form():1257 · _g_volume():1286 · _g_rr():1325 · _g_trend():1379 · _g_volat():1417 · grade():1456 · _grade_text():1498 · _fit():1542 · _state():1555 · _vol_x():1567 · _close_pos():1573 · setup_patterns():1579 · _touches():1733 · _touch_idx():1744 · _prior_trend():1755 · _st_done():1764 · _gp():1795 · _st_rect():1799 · _st_res():1854 · _seq():1910 · _st_tri():1926 · _env_line():1980 · _st_flag():1989 · _st_hs():2064 · st_patterns():2114 · st_geometry():2155
- L2168 v5.11 — mum formasyonları (bonus): candle_patterns():2178 · candles_for():2255 · candle_text():2260 · confirm_15m():2270 · swing_plan():2330 · ai_cfg():2416 · ai_regime():2427 · ai_prefilter():2449 · strat_universe():2478 · ai_evaluate():2496 · _day_chg():2555 · ai_fresh_breakout():2567 · ai_apply_15m():2578 · ai_summary():2592 · _row():2665 · _vals():2681 · _d():2695 · financials():2706 · cagr():2744 · yoy():2756 · fin_ratios():2764 · _share_chg():2794 · _money():2806 · _arrow():2817
- L2823 kalite skorları: piotroski():2824 · altman_z():2864 · consistency():2891
- L2924 değerleme: hist_eps_drop():2925 · value_path():2942 · value_sensitivity():3080 · dcf():3096 · reverse_dcf():3116 · pe_band():3138
- L3166 döngüsellik: _drawdowns():3167 · cyclicality():3192 · seasonality():3236
- L3257 değer notu: _score_band():3263 · value_grade():3273
- L3366 grafik serileri: pe_series():3367 · underwater():3388 · altman_contrib():3394 · _med():3460 · _pctl():3465 · _last_ok():3470 · _industry_type():3477 · class_metrics():3492 · _metric_scores():3520 · classify_company():3543
- L3612 iskonto oranı: capm():3613 · wacc_calc():3619 · _shares():3628 · _method():3635 · blend():3645 · _year_end_price():3665
- L3680 1) döngüsel & emtia: normalized_earnings():3681 · pb_roe():3716 · zigzag():3747 · _fy_end():3780 · cycle_timing():3792
- L3931 2) defansif: dividend_stats():3932 · ddm_two_stage():3993 · _trend():4006 · _row_check():4015 · defensive_models():4019 · _bn():4112
- L4122 3) büyüme teknolojisi: target_margin_dcf():4123 · reverse_target_dcf():4145 · ev_sales_regression():4166 · growth_models():4192 · recurring_checks():4251
- L4270 4) sermaye yoğun & donanım: roic_series():4271 · eva_value():4279 · hist_ev_ebitda():4299 · capital_models():4308 · cyclical_checks():4411
- L4439 v3.7 — yarım mum hacmi · fiyat boşlukları (gap) · grafik indikatörlerinin değerlendirmesi: bar_progress():4441 · vol_ratio():4486 · price_gaps():4497 · tf_kind():4538 · _ib_row():4547 · _slope_word():4551 · _ma_row():4559 · _rsi_row():4577 · _macd_row():4594 · _stoch_row():4612 · _boll_row():4628 · _dir_row():4653 · _adx_row():4668 · _vol_row():4681 · _atr_row():4697 · _wt_row():4709 · _nw_row():4725 · _zones_row():4741 · _div_row():4768 · _vwap_row():4783 · indicator_board():4810
- L4910 v3.8 — Çeyrek çeyrek patika: raporlanan / analist / model (yıllık tahminden dağıtılan): _q_ends():4915 · _spread():4920 · quarter_path():4942
- L5078 v3.9 — Mali yıl → çeyrek finansallar (SEC dönemlerinden ya da Yahoo çeyreklerinden): _ts():5084 · fiscal_quarters():5093 · _med_d():5250 · hist_rev_drop():5255 · hist_cagr():5266 · driver_hist():5274 · driver_trough():5366 · driver_margin_defaults():5374 · driver_defaults():5386 · driver_path():5412 · driver_sensitivity():5607 · setup_geometry():5633 · order_blocks():5709 · volume_spikes():5798 · bot_cfg():5873 · bot_signal_ai():5894 · bot_signal_filter():5938 · bot_slot():5960 · pair_slot():5968 · bot_size():5975 · bot_manage():5996 · ichi_bot_params():6149 · ichi_market_params():6154 · ichi_market_name():6163 · strat_params():6175 · strat_info():6212
- L6371 Doppelter Donchian: donchian_series():6372 · donchian_sim():6398 · _vx_at():6421 · strat_donchian():6433
- L6487 Flagge nach starkem Anstieg: _flag_at():6488 · strat_flag():6526
- L6579 Ichimoku (v5.1): ichimoku_series():6580 · ichi_kumo_ages():6597 · ichi_fresh_trigger():6613 · ichi_grade():6628 · ichi_age_text():6640 · _ichi_ok():6652 · _ichi_trend_ok():6662 · _ichi_bounce():6674 · _ichi_weekly_masks():6687 · _ichi_rule_masks():6710 · _ichi_rule_note():6726 · _ichi_classic():6740 · _ichi_staged_flags():6806 · _ichi_staged():6819 · strat_ichimoku():6901 · ichi_status():6929 · kijun_stop():6964 · cloud_stop():6980
- L7004 WaveTrend + Nadaraya-Watson (v5.1): nw_causal():7005 · wavetrend_series():7025 · _wt_cross_up():7036 · _wt_touch():7041 · _wt_sig_at():7045 · strat_wavetrend():7060
- L7104 plan, teyitler, skor: strat_plan():7105 · _weekly():7211 · _ck():7229 · check_15m():7238 · checks_score():7249 · strat_checks():7260 · _strat_score():7534 · strat_evaluate():7538 · strat_apply_15m():7568 · strat_summary():7580 · strat_fresh():7606 · bot_signal_strat():7618 · channel_stop():7690
- L7704 grafikte çizim: _steps():7705 · strategy_geometry():7715
- L7951 backtest: describe_strategy():7957 · _bt_ichi_staged():8004 · backtest_strategy():8129 · cmf():8374 · momentum():8383 · vw_macd():8388 · div_inds():8450 · div_ind_text():8456 · div_series():8467 · div_context():8501 · _div_at():8520 · div_scan():8589 · div_signal_at():8603 · div_pack():8623 · div_targets():8645 · _div_hit_rows():8659 · strat_divergence():8672 · div_many():8759 · div_ind_stats():8788 · pair_key():8908 · pair_parse():8912 · pair_cfg():8926 · eg_pvalue():8944 · _ols():8957 · adf_t():8967 · half_life():8987 · eg_test():9002 · _pair_idx():9016 · pair_frame():9025 · pair_zscore():9037 · pair_backtest():9067 · pair_verdict():9167 · pair_analyze():9198 · pair_rank_key():9232 · pair_signal_live():9241 · rot_cfg():9303 · rot_universe():9319 · rot_frame():9332 · rot_scores():9351 · rot_pick():9387 · _month_last():9404 · _rot_risk_on():9412 · rot_backtest():9422 · rot_rank():9513 · _first_ok():9560 · _clamp():9568 · _bitem():9572 · core_inputs():9577 · _mult():9650 · core_models():9665 · _in_band():9713 · merge_methods():9717 · value_label():9739
- L9751 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) und Short Interest: semis_ref():9794 · yoy_weekly():9805 · _nearest():9828 · si_frame():9839 · si_kpis():9896 · _ts_naive():9932 · _split_factor():9937 · si_split_adjust():9946 · _anchor_curve():9989 · si_fill():10001

## mock_data.py — 6.379 Zeilen · DATA_VERSION 5.37
Daten: Yahoo / SEC / FINRA mit Cache, Testdaten ohne Internet
- L59 Önbellek: _degraded():61 · _ttl_cache():78 · _pmap():103 · _num():112 · _g():120
- L129 Sembol evreni: _build_names():294 · company_name():318 · company_sector():322 · logo_url():326 · logo_state():341 · _logo_probe():349 · logo_check():368 · _logo_pool():384 · _seed():392
- L397 Sentetik (mock) fiyat — yalnızca bilinen semboller, veri gelmezse: _syn_vol():409 · _synth():421
- L444 Düşük seviye çekiciler: _clean_ohlc():446 · _split_batch():466 · _download():493 · _batch_short():507 · _batch_long():512 · _split_map():516 · _div_map():526 · get_history_max():539 · get_history():556 · get_ohlc():575 · _synth_intraday():587 · get_intraday():618 · add_emas():637
- L646 Fiyat özetleri (toplu): _ts_in():658 · us_hours():668 · _prev_session():686 · _et_min_de():696 · ext_window():703 · live_window():721 · live_merge():737 · us_regular_open():764 · ext_eligible():771 · market_phase():780 · _ext_phase_of():799 · _batch_ext():819 · _batch_ext5():826 · _ext_pick():832 · get_ext_quotes():904 · _ext_raw():938 · get_ext():956 · live_detail():977 · get_quotes():986 · _batch_live():1019 · get_live_quotes():1023 · get_quote():1049 · _mock_index_item():1060 · get_index_summary():1069
- L1088 Şirket / sembol detayı: _fi_get():1090 · _ts():1106 · _type_desc():1119 · _real_detail():1126 · _mock_detail():1200 · get_company_detail():1233
- L1246 Haberler (gerçek: yfinance) + başlık duyarlılığı: _sentiment():1255 · _age():1260 · _thumb_url():1271 · _parse_news_item():1282 · get_company_news():1317 · get_watchlist_news():1333 · _search_news():1347 · _top_score():1382 · _top_pick():1390 · get_forex_news():1410
- L1457 Ekonomik takvim (ForexFactory haftalık JSON → TradingEconomics → mock): tr_date_label():1479 · _calendar_all():1484 · _cal_tokens():1561 · cal_num():1568 · cal_eval():1581 · _tv_fmt():1595 · _tv_calendar():1610 · _attach_actuals():1645 · get_calendar_rows():1684
- L1733 Makro şerit, pariteler: _series_or_synth():1735 · get_macro_strip():1743 · fx_all():1765 · fx_pairs():1769 · fx_pair_for_symbol():1773 · fx_symbol():1778 · fx_meta():1782 · get_fx_list():1789 · get_fx_history():1801
- L1809 Sektörler: günlük performans, aylık performans, şirket ısı haritası: sector_by_etf():1811 · get_sector_performance():1815 · get_sector_month_perf():1822 · get_sector_constituents():1837
- L1852 Swing tarayıcı evreni + bilanço takvimi: get_universe_history():1855 · get_earnings_map():1874 · earnings_days():1894
- L1906 Top movers / losers (Yahoo tarayıcıları): _screen_quotes():1908 · _fallback_movers():1921 · get_top_movers():1928 · get_top_losers():1940 · _mv_queries():1967 · _mv_screen():1990 · _mv_trending():2010 · mv_region():2026 · _mv_row():2036 · _mv_fill_ext():2065 · _mv_mock_pool():2116 · get_mover_pool():2134 · mv_default_session():2164 · mv_live():2171 · rank_movers():2190 · get_movers():2221
- L2233 v5.3 — Bilanço takvimine her zaman eklenen büyük şirketler: earn_focus():2240
- L2247 Yaklaşan IPO'lar: _mock_ipos():2249 · get_upcoming_ipos():2263
- L2309 Fear & Greed (CNN): _fg_label():2311 · get_fear_greed():2330
- L2352 Ucuz şirketler (PEG / Forward PE) — Yahoo "undervalued_large_caps": get_value_stocks():2355
- L2396 Sembol arama (yerel + Yahoo Search): _local_type():2402 · search_symbols():2417
- L2447 Teşhis: get_data_health():2450 · _num_money():2479 · _nasdaq_screener():2495 · _snapshot_fallback():2510 · get_market_snapshot():2530 · get_daily_batch():2562 · get_intraday_batch():2583 · _rss_fetch():2612 · _rss_to_items():2644 · _yahoo_rss():2673 · _google_rss():2682 · _dedupe_news():2690
- L2701 v3.3 — Finansal tablolar, analist tahminleri ve rakip listesi: _clean_stmt():2703 · get_statements():2719 · _fiscal_year0():2738 · _pct_val():2751 · get_analyst():2759 · get_dividends():2924 · _div_disk():2974 · _yh_chart_month():3005 · get_yield_px():3033 · get_risk_free():3062 · peer_group():3076 · is_cyclical_industry():3084 · peer_universe():3089 · peer_source():3115 · get_peers():3129 · usd_rate():3162 · _okv():3199 · _info_safe():3207 · _px_for():3228 · _snap_cap():3245 · _val_from_info():3257 · _val_fill():3299 · get_valuation():3379 · _val_alt():3416 · get_valuations():3457 · sec_ua():3507 · sec_status():3511 · _sec_down():3516 · _sec_get():3522 · sec_pack():3546 · sec_unpack():3553 · _sec_mirror():3561 · sec_mirror():3573 · _sec_cik_map():3582 · sec_cik():3597 · _sec_filings():3607 · _local():3624 · sec_parse_instance():3628 · sec_parse_labels():3668 · _humanize():3702 · _sec_label():3714 · _days():3725 · sec_revenue_breakdown():3732 · sec_kpis():3803 · _sec_folder():3867 · _sec_filing_data():3872 · get_revenue_breakdown():3899 · _rev_breakdown_direct():3918
- L3970 v3.8 — Çeyrek verileri: raporlanan çeyrekler + analistlerin çeyrek tahminleri (0q, +1q): get_quarterly():3973
- L4073 v3.9 — Analist görüşleri ve beklentiler · çeyrek finansallar (SEC companyfacts + Yahoo): get_analyst_detail():4076 · _sec_instant_series():4213 · _sec_periods():4261 · get_sec_quarterly():4275 · _sec_facts_pack():4306 · get_av_quarterly():4374 · get_yf_quarterly_fin():4417 · _f_or_none():4471 · us_today():4476 · _nasdaq_earn_day():4480 · _finnhub_earn():4521 · earnings_week_start():4543 · get_earnings_week():4553 · _earn_scan():4572 · _yf_earn_dates():4584 · earnings_verdict():4606 · _earnings_info():4616 · get_earnings_info():4753 · uw_token():4793 · uw_status():4797 · _uw_get():4801 · get_uw_darkpool():4826 · text_sentiment():4920 · _mentions():4943 · _reddit_token():4960 · _reddit_posts():4977 · get_reddit_trending():5015 · _stocktwits():5039 · x_token():5068 · _gate_ok():5077 · _gate_fail():5082 · _gate_ok_reset():5089 · _gate_msg():5093 · _x_posts():5101 · finnhub_key():5136 · _finnhub_social():5140 · _score_posts():5192 · sentiment_label():5214 · hype_level():5220 · _social_sentiment():5235 · get_sentiment():5335 · sentiment_reset():5353 · news_text_score():5429 · news_type():5443 · _nitem():5455 · alphavantage_key():5467 · brave_key():5471 · _rss_news():5475 · _gated():5491 · _news_google():5509 · _news_yahoo():5515 · _news_sa():5520 · _news_nasdaq():5525 · _news_finnhub():5529 · _news_av():5550 · _brave_get():5584 · _brave_ts():5589 · _news_brave():5605 · _x_web():5621 · _sec_8k():5645 · get_wsb_top():5691 · get_stocktwits_trending():5710 · _news_scan():5729 · _news_pulse():5772 · get_news_pulse():5816 · _rate_score():5835 · hype_index():5840 · overall_sentiment():5913 · get_market_pulse():5928 · market_pulse_reset():5947 · _sec_ttm():5965 · _sec_annual():6005 · get_latest_basis():6019
- L6083 v5.13 — Long Term: Halbleiter-Kurse (PHLX SOX) und Short Interest (FINRA): get_semis_price():6128 · _finra_sym():6145 · finra_rows():6149 · _finra_si():6167 · get_share_profile():6197 · si_settlements():6246 · _mock_si():6261 · get_short_interest():6278 · si_schedule():6311
- L6324 v5.16 — Long Term: CBOE Volatility Index (VIX) · 1D / 5D / 1M / 6M / YTD / 1Y / 5Y / Max: _mock_vix_daily():6329 · _mock_vix_bars():6348 · get_vix():6367

## chart.py — 3.230 Zeilen · CHART_VERSION 5.37 · UI_VERSION 5.37
Chart-Komponente (pulse_chart), Browser-Sicherung (Vault), Long-Term-Grafiken
- L1 Anfang: norm_tf():61 · tf_name():68 · tf_short():72 · is_intraday():76 · interval_list():80 · _color():112 · merge_cfg():117 · _to_4h():172 · _resample():193 · _to_weekly():202 · _to_monthly():206 · norm_lb():236 · lb_days():240 · _intraday_period():250 · lookback_start():260 · visible_bars():276 · chart_data():290 · lookback_note():317 · _ser():337 · build_payload():350 · key_zones():445 · data_token():466 · frontend_version():481 · _component():493 · missing_frontend():502 · _ver_tuple():850 · _list_version():858 · list_versions():863 · _list_component():875 · list_available():903 · sortable_list():907 · _macro_html():1067 · _macro_version():1074 · macro_versions():1079 · _macro_component():1092
- L1124 v5.12 — Browser-Sicherung (localStorage): _vault_component():1166 · vault():1180
- L1195 v5.36 — Markets: mechanische 4-in-1 Weltzeituhr (London · Tokio · New York · Frankfurt): _clock_component():1656 · world_clock():1671
- L1688 v5.13 — Long Term: Halbleiter-Chart (Kurs vs. Forward EPS) und Short-Interest-Chart (3 Tabs): _lt_fill():2402 · semis_html():2407 · si_html():2412 · _ms_lt():2418 · _lt_ser():2426 · vix_data():2431 · vix_html():2478 · econ_html():3076 · _nokbd_sel():3149 · macro_available():3156 · macro_map():3160 · render_chart():3170 · check_alerts():3194 · alert_text():3228

## macro.py — 1.053 Zeilen · MACRO_VERSION 5.37
Makro-Modul (pulse_macro)
- L1 Anfang: _parse_countries():277 · flag_emoji():302 · _now():315 · _num():319 · period_end():329 · period_label():357 · age_days():377 · _shift_months():387 · _get():404 · _code():423 · parse_sdmx():428 · _parse_sdmx_xml():455 · _pkey():488 · parse_imf():500 · fetch_imf():518 · parse_bis():546 · fetch_bis():578 · _oecd_pref():606 · parse_oecd():636 · _oecd_dims_from_structure():691 · _oecd_try():701 · fetch_oecd():709 · parse_wb():746 · fetch_wb():760 · merge():793 · build_payload():805 · _snap_path():852 · load_snapshot():856 · save_snapshot():865 · _count():877 · refresh():881 · _usable():928 · _set_snap():932 · _bg_refresh():938 · start_refresh():951 · get_macro():962 · is_loading():998 · reset_cache():1003 · fmt_pct():1011 · top():1015 · profile():1024 · bin_index():1040 · status_text():1047

## econ.py — 1.116 Zeilen · ECON_VERSION 5.37
Macro & Economic Data (Markets, unter der Global-Macro-Karte): FRED / OECD / IMF / ECB / Weltbank
- L1 Anfang: _s():91 · _rec():102 · _now():243 · _num():247 · _rnd():257 · _headers():261 · _get():266 · _post():277 · _note():294 · _get_retry():298 · set_keys():309 · _mdate():321 · _period_to_date():325 · _sdmx_rows():337 · _series():349 · _is_quarterly():355 · parse_oecd():367 · fetch_oecd():402 · parse_oecd_q():443 · parse_bls():482 · parse_dbnomics():507 · fetch_bls():527 · parse_bea():555 · fetch_bea():582 · parse_gh():604 · fetch_gh():626 · _wb_rows():646 · parse_wb_latest():654 · parse_wb_gold():669 · fetch_wb():692 · fetch_ecb():710 · _gidx():732 · _qidx():736 · transform():740 · encode():764 · _raw_of():776 · resolve():797 · _cinfo():825 · _g20():830 · xbars():834 · _qlab():874 · heat():878 · meta():903 · build_payload():908 · _snap_path():953 · load_snapshot():957 · save_snapshot():966 · _usable():978 · refresh():982 · _set_snap():1024 · _bg_refresh():1030 · start_refresh():1043 · _due():1053 · get_econ():1066 · is_loading():1108 · reset_cache():1113

## worker.py — 150 Zeilen · WORKER_VERSION 5.37
24/7-Worker für einen PC / VPS (Shared mode)
- L1 Anfang: _load_secrets():42 · configure():63 · status_line():88 · main():97

## broker.py — 184 Zeilen · BROKER_VERSION 5.37
Broker-Anbindung
- L1 Anfang: cfg():34 · enabled():53 · kill_switch():58 · ib_contract_spec():62 · _log():76 · _count_ok():86 · _ib():97 · _ib_place():116 · mirror():131 · install():177

## backtest_app.py — 743 Zeilen
Backtest Lab — eigene Streamlit-App (Oberfläche); Rechnen in btlab/
- L88 Speicher, Daten, Zugang: _secret():89 · get_store():97 · _yahoo():105 · CachedYahoo [class]:109 · get_source():119 · gate():126
- L140 Formatierung: fmt():141 · cls():153 · badge():163
- L169 Formular: _opt():170 · _decimals():177 · group_inputs():182 · form():207 · _load_rec_cached():308 · load_rec():313 · ledger_df():319
- L327 Ergebnisse: metrics_table():328 · equity_chart():353 · dd_chart():365 · regime_tables():379 · trade_log():429 · hold_tab():446 · _chart_payload():500 · chart_tab():504 · model_note():532 · show_result():544 · run_now():637 · intro():653 · history_view():672 · run_picker():690 · main():717

## btlab/config.py — 533 Zeilen
Backtest Lab: Einstellungen, Optionen, Ein-Änderung-Regel (diff)
- L1 Anfang: _c():40 · _n():45 · _i():50
- L54 strateji parametreleri (engine sınırlarıyla aynı)
- L113 filtreler
- L180 çıkışlar: strat_label():267 · spec_of():271 · field():275 · is_crypto():285 · visible():293 · _cast():309 · _num():325 · norm_group():333 · _compat():353 · default_cfg():378 · normalize():388 · clean_tickers():412 · flatten():421 · diff():434 · primary():445 · describe():465 · nice_key():473 · fmt_num():479 · nice_val():486 · cfg_hash():504 · _active():509 · summary():522

## btlab/universe.py — 193 Zeilen
Backtest Lab: Universen (S&P 500 / Nasdaq-100 historisch, Russell 2000, Krypto, eigene Liste)
- L1 Anfang: yahoo_sym():39 · _get():43 · _flat_cols():50 · parse_constituents():56 · parse_changes():63 · reconstruct():82 · is_member():97 · parse_iwm():107 · _cached():121 · resolve():130 · _done():188

## btlab/data.py — 129 Zeilen
Backtest Lab: Kursdaten (Yahoo / Pickle), Fingerabdruck
- L1 Anfang: clean():16 · PickleSource [class]:37 · YahooSource [class]:69 · fingerprint():108 · calendar():117 · realized_vol():126

## btlab/strategies.py — 330 Zeilen
Backtest Lab: Signale 1:1 aus engine.py (Gen.at), Pattern breakout (AIGen)
- L1 Anfang: strat_params():21 · make():48 · _Base [class]:54 · Gen [class]:106 · AIGen [class]:248 · asof_true():301 · plan():309

## btlab/exits.py — 275 Zeilen
Backtest Lab: Ausstiegsmotor (Strategie-Standard + Stop / Ziel / Trailing / Zeit)
- L1 Anfang: _ok():23 · simulate():27 · _g():219 · _trail_name():226 · why_text():245

## btlab/filters.py — 195 Zeilen
Backtest Lab: Marktregime (nur Vergangenheitsdaten) und Einstiegsfilter
- L1 Anfang: hysteresis():16 · Market [class]:33 · allow():128 · vol_scale():188

## btlab/sim.py — 419 Zeilen
Backtest Lab: ein Lauf (Universum → Daten → Signale → Filter → Ausstieg → Kennzahlen → Regime)
- L1 Anfang: _gen():34 · _noop():48 · run():52 · _trade():266 · trades_frame():338 · _checks():345 · _warnings():374 · _seal():386 · verdict():398

## btlab/metrics.py — 242 Zeilen
Backtest Lab: Kennzahlen, Portfoliomodell, Deflated Sharpe
- L1 Anfang: norm_cdf():23 · norm_ppf():27 · daily_book():55 · _unit_path():95 · risk_returns():123 · side_returns():162 · returns():176 · kpis():181 · exposure():215 · deflated_sharpe():228

## btlab/regime.py — 232 Zeilen
Backtest Lab: Regime-Analyse, Ex-post-Bärenphasen, Vorschläge (je eine Änderung)
- L1 Anfang: expost_phases():20 · detection_lag():51 · _pf():65 · matrix():70 · gap_stats():94 · _row():111 · suggestions():118 · bull_bear_table():221

## btlab/checks.py — 152 Zeilen
Backtest Lab: Lookahead-Test (abgeschnittene Daten), Ausführung, Daten, Stichprobe
- L1 Anfang: _same():19 · lookahead_signals():32 · _brief():61 · lookahead_market():68 · execution():98 · data_quality():121 · sample_size():136 · market_builder():143

## btlab/chartdata.py — 402 Zeilen
Backtest Lab: Trade-Chart-Daten (Indikatoren, Filterstreifen, Trades, Stop-Verlauf) → assets/
- L1 Anfang: _fin():28 · _r():35 · _s():39 · _Win [class]:44 · _labels():63 · _stock_state():70 · _decimals():81 · _indicators():86 · _shapes():185 · build():219 · chart_height():384 · html():389 · frame_height():399

## btlab/store.py — 355 Zeilen
Backtest Lab: Speicher (lokal / GitHub btlab/), ledger.csv, LAB_NOTES.md
- L1 Anfang: _jsonable():30 · ledger_row():47 · _csv():68 · _dev_only():72 · hold_bytes():79 · hold_load():89 · _Base [class]:97 · LocalStore [class]:189 · GitHubStore [class]:217 · _f():288 · _num():300 · hold_txt():308 · _effect():317 · notes():327

## btlab/cli.py — 142 Zeilen
Backtest Lab: Kommandozeile für Claude
- L1 Anfang: _store():24 · _set():38 · main():53

