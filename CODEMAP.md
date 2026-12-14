# Pulse — Code-Karte (automatisch erzeugt)

Erzeugt mit `python tools/codemap.py`. Zeilennummern gelten genau für diesen Stand — nach jeder Änderung neu erzeugen.

So benutzen: Erst hier die Stelle suchen, dann gezielt lesen (`grep -n`, `sed -n 'A,Bp'`). Ganze Dateien nicht komplett lesen.

## app.py — 13.624 Zeilen · APP_VERSION 5.52
Streamlit-Oberfläche: Seiten, Panels, Bots, Login, Profil, Browser-Sicherung
Seiten (main): Markets → render_piyasalar · Valuation → render_value · Long Term → render_longterm · Short Term → render_short · Demo → render_demo · Backtest → render_backtest · Forex & News → render_forex
- L1 Anfang: _mod_versions():78 · _reload_lock():85 · _stale_opt():90
- L131 Ayarlar (Streamlit Secrets / ortam değişkenleri) → backend + veri katmanı: _sec():133 · _boot_config():146 · _monitor_boot():180
- L188 Tasarım sabitleri
- L236 Streamlit sürüm uyumluluğu (use_container_width → width="stretch"): _wkw():241 · _light_fig():253 · _time_x():267 · _smooth_pan():285 · plot():305 · picked_x():318 · table():333 · button():337 · toggle():341 · lmap():368 · H():373
- L382 Kalıcı durum (link tıklamalarında kaybolmasın) + query param: _store():388 · _qp():441 · _pl_v514():465 · _profile_of_session():483 · _profile_load():514 · _save_state():554 · link():649 · _consume():655 · anchor():676 · reorder_merge():684 · apply_move():696 · move_item():717
- L779 Biçim yardımcıları: safe_url():781 · esc():786 · tr():791 · pct():801 · chg():811 · ext_html():822 · ext_text():828 · ext_row():833 · px_when():838 · pdec():852 · money():862 · big():870 · col():883 · _av_ini():890 · avatar():895 · svg_spark():919 · src_chip():934 · badge():942 · seg():946 · step_head():971
- L977 Stil
- L2075 Grafikler: _layout():2077 · _rangebreaks():2087 · handle_chart_event():2117 · apply_pending_tf():2145 · render_big_chart():2154 · candle_label():2183 · price_chart():2191 · compute_tech():2224 · gauge():2250 · pivots():2265
- L2274 Üst bar + arama: render_search():2302 · theme_vars():2430 · theme_css():2444 · panel():2462 · notes_body():2468 · _notify_save():2500 · notify_settings():2515 · notify_pull():2605 · _pulse_live_impl():2642 · _tail_open():2664 · _chart_tail_body():2679 · account_body():2702 · render_sidebar():2753 · render_header():2778 · health_panel():2804
- L2821 BÖLÜM: PİYASALAR: range_controls():2823 · period_stats():2838
- L2853 v4.0 — Bilanço (earnings): şirket özetindeki kart + haftalık takvim: _eday():2859 · _est_snapshot():2866 · earnings_card():2874 · _ecal_item():2977 · _ecal_slot():3008 · render_earnings_week():3020 · _next_earn_txt():3087 · render_chart_panel():3101 · grade_color():3191 · _grade_cached():3205 · _toggle_ind():3209 · render_tech():3214 · render_sr():3306 · news_link():3339 · news_rows():3348
- L3371 v4.8 — izleme listelerinde özel sıralama (sürükle-bırak + ↑ / ↓), kalıcı: av_parts():3373 · list_event():3389 · _wl_set():3400 · watch_list_ui():3409 · _wl_resolve():3446 · _wl_pick():3469 · _wl_label():3485 · render_watchlist_compact():3490 · squarify():3540 · html_treemap():3583 · heat_color():3605 · render_sector_block():3610 · render_sector_map():3628 · _mv_cap_txt():3662 · _ipo_clean():3672 · _ipo_watch():3699 · render_movers():3716 · _toggle_wc():3801 · _world_clock_body():3806 · render_world_clock_block():3826 · _macro_fallback():3847 · _macro_section():3865 · _econ_section():3907 · _econ_mp():3930 · _econ_render():3937 · _econ_poll_impl():3954 · render_piyasalar():3978
- L4052 BÖLÜM: DEĞER ANALİZİ: _fill_self_vals():4054 · value_bundle():4111 · vp_state():4221 · vp_kwargs():4302 · build_path():4332 · _vg_changed():4345 · _vg_reset():4361 · render_basis():4371 · value_cfg():4403 · _model_kwargs():4510 · fin_bar_chart():4514 · rgba():4532 · _clean():4540 · bar_fig():4544 · line_fig():4575 · eps_proj_fig():4595 · _scatter_pts():4625 · peer_scatter():4638 · fair_path_chart():4674 · quarter_bar_fig():4756 · _src_badge():4782 · render_quarters():4794 · _cell():4899 · _nm():4921 · _vmark():4926 · render_value():4937 · render_value_head():4974 · _qv():5057
- L5069 v4.1 çeyrek sonuçları (çok yıllı grafik): quarter_rows():5080 · quarters_fig():5086 · _fy_tag():5140 · render_fund_quarters():5145 · _quarter_table():5204 · render_analyst_panel():5262 · _an_rating():5288 · _an_gauge():5296 · _an_chip():5320 · _an_cards():5327
- L5437 v4.2 Fundamentals: çeyrek detayı (drill-down): _fd_key():5468 · _fd_close():5472 · _fd_year_cb():5482 · _fd_cat_cb():5492 · _fd_chg():5498 · fd_fig():5510 · render_fund_drill():5557 · render_value_fundamentals():5707 · _sc_chg():5772 · _fund_rest():5778 · fmt_count():5840 · _fy_label():5853 · render_revenue_mix():5860
- L5956 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) · Short Interest (FINRA): _lt_colors():5961 · _ms():5974 · _rnd():5982 · render_lt_semis():5990 · _si_options():6019 · _si_label():6029 · _si_fmt_sh():6034 · si_data():6042 · render_lt_short():6070 · render_lt_vix():6133 · _quote_box():6147 · render_lt_quote():6155 · render_longterm():6165
- L6229 BÖLÜM: SHORT TERM (Swing & Kısa Vade): run_scan():6232 · get_regime():6245 · _flt_reset():6256 · cond_editor():6265 · render_filter_editor():6290
- L6321 kayıtlı filtreler: flt_snapshot():6322 · apply_pending_filter():6329 · render_saved_filters():6349 · _seed_journal():6410 · opp_chart():6423
- L6443 YAPAY ZEKA TRADE FIRSATLARI: _pl():6463 · _plf():6467 · st_overlay():6472 · _bar_date():6554 · render_flow_box():6561 · _sbar():6638 · render_market_pulse():6644 · render_sentiment_box():6717 · _pulse_section():6827 · strat_legend():6837 · render_st_focus():6859 · state_style():6937 · ai_token():6954 · run_ai_scan():6961 · run_strat_scan():7034 · run_ichi_scan():7066 · ai_chart():7102 · push_notes():7129 · strat_steps_html():7170 · conf_checks_html():7181 · render_ai_opps():7206 · _live_pc():7400 · _side_chip():7408 · _side_cell():7419 · render_ai_detail():7424
- L7517 v4.3 — Demo hesabı (kâğıt işlem) + otomatik işlem botları: _me():7528 · toast_later():7533 · flush_toasts():7538 · orders_check():7543 · _demo_sig():7559 · _orders_live_impl():7568 · demo_state():7595 · demo_resolve():7605 · demo_order():7625 · demo_limit():7678 · _log_col():7690 · _demo_actions():7696 · alloc_html():7762 · bot_profit_fig():7779 · _bot_when():7803 · _bots_body():7810 · render_bots_section():7955 · render_demo():7967 · px_step():7977 · result_line():7991 · sltp_inputs():8002 · _next_tp():8062 · orders_editor():8068 · _acct_opt():8114 · _demo_acc_cb():8118 · render_demo_accounts():8125 · _demo_create_form():8153 · _demo_manage():8180 · rc_resolve():8253 · rc_options():8272 · _san():8281 · _is_frac():8285 · risk_size():8290 · render_risk_calc():8313 · breach_html():8430 · _guard_keys():8446 · _guard_cb():8451 · pl_b():8464 · render_risk_panel():8477 · render_pending():8566 · _render_demo_body():8642
- L8976 v5.8 — ÇOKLU İNDİKATÖR UYUMSUZLUĞU · PAIR LAB · MOMENTUM ROTASYONU: div_params():8982 · div_settings_ui():8993 · div_guide_html():9048 · div_breakdown_html():9065 · _yf_period():9100
- L9106 Pair Lab: pl_cfg():9113 · pl_pairs():9120 · run_pair_lab():9133 · run_pair_detail():9160 · _pl_token():9172 · _pl_run_cb():9176 · _pl_to_bot_cb():9183 · _pl_kpi_row():9190 · render_pair_lab():9211 · render_pair_detail():9359
- L9437 Momentum rotation: ro_cfg():9442 · ro_universe():9451 · run_rotation():9458 · _ro_to_bot_cb():9475 · render_rotation():9480 · _worker_chip():9624 · _bot_uni_txt():9636 · _bot_size_txt():9643 · _bot_extra_html():9651 · _bot_auto_name():9709 · _bot_size_box():9720 · _flt_card():9728 · render_bot_form():9743 · _bot_form_special():9843 · _bot_add():9913 · render_short():9924 · render_own_filter():9946 · render_journal():10144
- L10199 BÖLÜM: BACKTEST (Strateji Laboratuvarı): bt_symbol():10204 · _bt_quick_pick():10213 · _data_token():10219 · bt_cfg():10227 · _bt_xmin():10245 · _bt_reset():10251 · _bt_load():10261 · run_backtest():10294 · _bt_custom_rules():10315 · _bt_strategy_rules():10389 · _bt_strat_cb():10501 · _ichi_preset_cb():10508 · _bt_settings():10523 · _kpi():10582 · _bt_results():10587 · render_backtest():10831
- L10869 BÖLÜM: FOREX & HABERLER: _cal_sync():10874 · _cal_set():10878 · cal_currency_picker():10884 · render_calendar():10910 · render_forex():10985
- L11119 AKIŞ
- L11122 GİRİŞ EKRANI (Pulse — App Entry tasarımı) · şimdilik her e-posta / şifre kabul edilir: _ecss():11138 · _eb_wave():11272 · _entry_bg():11278 · _pw_norm():11315 · _pw_hash():11319 · _pw_check_raw():11325 · _pw_check():11336 · _same():11350 · _norm_email():11354 · _rec():11358 · _users_of():11364 · auth_store():11376 · auth_load():11407 · auth_user():11416 · _auth_write():11422 · auth_upsert():11442 · auth_remove():11464 · auth_save():11471 · owner_key():11476 · _temp_password():11484 · secrets_snippet():11488 · _auth_guard():11500 · _auth_locked():11505 · _auth_fail():11516 · _client_tag():11520 · auth_valid():11530 · is_owner():11551 · _sign_in():11555 · _auth_header():11613 · _auth_msg():11620 · _set_mode():11626 · _btn_link():11633 · _mask_email():11637 · _send_code():11642 · _where_hint():11663 · render_auth():11674 · _render_reset():11809 · _mail_temp_pw():11939 · users_admin():11953 · setup_status():12005 · imprint_html():12057 · render_footer():12096
- L12134 v5.12 — Dauerhaft speichern: Server (+ GitHub-Datenspeicher) und Browser-Sicherung: _vault_ns():12139 · _vault_when():12143 · _vault_sum_txt():12151 · _vault_check():12157 · browser_vault():12192 · render_vault_prompt():12233 · storage_line_html():12268 · main():12436 · _mon():12480 · vtype_choice():12487 · checks_html():12506 · cycle_fig():12518 · yield_fig():12548 · debt_fig():12605 · timing_html():12623 · fair_value_html():12662 · _divst_live():12711 · _div_card():12739 · render_value_model():12754 · render_model_drivers():12881 · render_value_future():12961 · parse_peers():13230 · render_peer_editor():13239 · _quote_card():13279 · _is_fin():13304 · render_value_peers():13313 · render_value_cycle():13463 · render_value_quality():13569

## backend.py — 3.314 Zeilen · BACKEND_VERSION 5.52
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

## engine.py — 10.195 Zeilen · ENGINE_VERSION 5.52
Rechnen: Indikatoren, Muster, Strategien, Bot-Regeln, Backtests, Bewertung, Long-Term-Daten
- L29 Biçim yardımcısı (Türkçe sayı): fmt_num():31 · _last():48 · _ok():56
- L61 Temel indikatör serileri: sma():63 · ema():68 · rsi():73 · stoch_k():82 · williams_r():89 · cci():96 · mfi():104 · macd():114 · atr():120 · boll_pctb():128 · relvol():135 · pct_ret():140 · _bench_rs():144 · _const():152 · find_indicators():236 · fmt_ind_value():264
- L280 KOŞUL MOTORU: suggested_condition():312 · normalize_conds():317 · cond_text():342 · needed():347 · compute_series():356 · _rhs():369 · eval_series():375 · eval_last():398
- L424 SWING TARAYICI: classify_setup():431 · trade_levels():449 · _score():478 · scan():488
- L530 PİYASA REJİMİ: market_regime():532 · _extra_need():584 · describe():593 · _bt_finish():622 · backtest():671 · wavetrend():802 · nadaraya_watson():812 · pivot_points():832 · divergences():856 · ranked_sr_zones():892 · bollinger():950 · stoch():958 · adx():968 · supertrend():982 · vidya():1009 · volatility_stop():1050 · obv():1078
- L1085 Formasyon tespiti — klasik grafik formasyonları: _slope():1087 · chart_patterns():1096 · _f():1194 · _g_momentum():1198 · _g_form():1257 · _g_volume():1286 · _g_rr():1325 · _g_trend():1379 · _g_volat():1417 · grade():1456 · _grade_text():1498 · _fit():1542 · _state():1555 · _vol_x():1567 · _close_pos():1573 · setup_patterns():1579 · _touches():1733 · _touch_idx():1744 · _prior_trend():1755 · _st_done():1764 · _gp():1795 · _st_rect():1799 · _st_res():1854 · _seq():1910 · _st_tri():1926 · _env_line():1980 · _st_flag():1989 · _st_hs():2064 · st_patterns():2114 · st_geometry():2155
- L2168 v5.11 — mum formasyonları (bonus): candle_patterns():2178 · candles_for():2255 · candle_text():2260 · confirm_15m():2270 · swing_plan():2330 · ai_cfg():2416 · ai_regime():2427 · ai_prefilter():2449 · strat_universe():2478 · ai_evaluate():2496 · _day_chg():2555 · ai_fresh_breakout():2567 · ai_apply_15m():2578 · ai_summary():2592 · _row():2665 · _vals():2681 · _d():2695 · financials():2706 · cagr():2744 · yoy():2756 · sh_returns():2764 · fin_ratios():2806 · _share_chg():2836 · _money():2848 · _arrow():2859
- L2865 kalite skorları: piotroski():2866 · altman_z():2906 · consistency():2933
- L2966 değerleme: hist_eps_drop():2967 · value_path():2984 · value_sensitivity():3122 · dcf():3138 · reverse_dcf():3158 · pe_band():3180
- L3208 döngüsellik: _drawdowns():3209 · cyclicality():3234 · seasonality():3278
- L3299 değer notu: _score_band():3305 · value_grade():3315
- L3408 grafik serileri: pe_series():3409 · underwater():3430 · altman_contrib():3436 · _med():3502 · _pctl():3507 · _last_ok():3512 · _industry_type():3519 · class_metrics():3534 · _metric_scores():3562 · classify_company():3585
- L3654 iskonto oranı: capm():3655 · wacc_calc():3661 · _shares():3670 · _method():3677 · blend():3687 · _year_end_price():3725
- L3740 1) döngüsel & emtia: normalized_earnings():3741 · pb_roe():3776 · zigzag():3808 · _fy_end():3841 · cycle_timing():3853
- L3992 2) defansif: dividend_stats():3993 · ddm_two_stage():4054 · _trend():4067 · _row_check():4076 · defensive_models():4080 · _bn():4173
- L4183 3) büyüme teknolojisi: target_margin_dcf():4184 · reverse_target_dcf():4206 · ev_sales_regression():4227 · growth_models():4253 · recurring_checks():4312
- L4331 4) sermaye yoğun & donanım: roic_series():4332 · eva_value():4340 · hist_ev_ebitda():4360 · capital_models():4369 · cyclical_checks():4473
- L4501 v3.7 — yarım mum hacmi · fiyat boşlukları (gap) · grafik indikatörlerinin değerlendirmesi: bar_progress():4503 · vol_ratio():4548 · price_gaps():4559 · tf_kind():4600 · _ib_row():4609 · _slope_word():4613 · _ma_row():4621 · _rsi_row():4639 · _macd_row():4656 · _stoch_row():4674 · _boll_row():4690 · _dir_row():4715 · _adx_row():4730 · _vol_row():4743 · _atr_row():4759 · _wt_row():4771 · _nw_row():4787 · _zones_row():4803 · _div_row():4830 · _vwap_row():4845 · indicator_board():4872
- L4972 v3.8 — Çeyrek çeyrek patika: raporlanan / analist / model (yıllık tahminden dağıtılan): _q_ends():4977 · _spread():4982 · quarter_path():5004
- L5140 v3.9 — Mali yıl → çeyrek finansallar (SEC dönemlerinden ya da Yahoo çeyreklerinden): _ts():5146 · fiscal_quarters():5155 · _med_d():5312 · hist_rev_drop():5317 · hist_cagr():5328 · driver_hist():5336 · driver_trough():5428 · driver_margin_defaults():5436 · driver_defaults():5448 · driver_path():5474 · driver_sensitivity():5669 · setup_geometry():5695 · order_blocks():5771 · volume_spikes():5860 · bot_cfg():5935 · bot_signal_ai():5956 · bot_signal_filter():6000 · bot_slot():6022 · pair_slot():6030 · bot_size():6037 · bot_manage():6058 · ichi_bot_params():6211 · ichi_market_params():6216 · ichi_market_name():6225 · strat_params():6237 · strat_info():6274
- L6433 Doppelter Donchian: donchian_series():6434 · donchian_sim():6460 · _vx_at():6483 · strat_donchian():6495
- L6549 Flagge nach starkem Anstieg: _flag_at():6550 · strat_flag():6588
- L6641 Ichimoku (v5.1): ichimoku_series():6642 · ichi_kumo_ages():6659 · ichi_fresh_trigger():6675 · ichi_grade():6690 · ichi_age_text():6702 · _ichi_ok():6714 · _ichi_trend_ok():6724 · _ichi_bounce():6736 · _ichi_weekly_masks():6749 · _ichi_rule_masks():6772 · _ichi_rule_note():6788 · _ichi_classic():6802 · _ichi_staged_flags():6868 · _ichi_staged():6881 · strat_ichimoku():6963 · ichi_status():6991 · kijun_stop():7026 · cloud_stop():7042
- L7066 WaveTrend + Nadaraya-Watson (v5.1): nw_causal():7067 · wavetrend_series():7087 · _wt_cross_up():7098 · _wt_touch():7103 · _wt_sig_at():7107 · strat_wavetrend():7122
- L7166 plan, teyitler, skor: strat_plan():7167 · _weekly():7273 · _ck():7291 · check_15m():7300 · checks_score():7311 · strat_checks():7322 · _strat_score():7596 · strat_evaluate():7600 · strat_apply_15m():7630 · strat_summary():7642 · strat_fresh():7668 · bot_signal_strat():7680 · channel_stop():7752
- L7766 grafikte çizim: _steps():7767 · strategy_geometry():7777
- L8013 backtest: describe_strategy():8019 · _bt_ichi_staged():8066 · backtest_strategy():8191 · cmf():8436 · momentum():8445 · vw_macd():8450 · div_inds():8512 · div_ind_text():8518 · div_series():8529 · div_context():8563 · _div_at():8582 · div_scan():8651 · div_signal_at():8665 · div_pack():8685 · div_targets():8707 · _div_hit_rows():8721 · strat_divergence():8734 · div_many():8821 · div_ind_stats():8850 · pair_key():8970 · pair_parse():8974 · pair_cfg():8988 · eg_pvalue():9006 · _ols():9019 · adf_t():9029 · half_life():9049 · eg_test():9064 · _pair_idx():9078 · pair_frame():9087 · pair_zscore():9099 · pair_backtest():9129 · pair_verdict():9229 · pair_analyze():9260 · pair_rank_key():9294 · pair_signal_live():9303 · rot_cfg():9365 · rot_universe():9381 · rot_frame():9394 · rot_scores():9413 · rot_pick():9449 · _month_last():9466 · _rot_risk_on():9474 · rot_backtest():9484 · rot_rank():9575 · _first_ok():9623 · _clamp():9631 · _bitem():9635 · core_inputs():9640 · _mult():9729 · core_models():9744 · _in_band():9824 · merge_methods():9828 · value_label():9850
- L9862 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) und Short Interest: semis_ref():9905 · yoy_weekly():9916 · _nearest():9939 · si_frame():9950 · si_kpis():10007 · _ts_naive():10043 · _split_factor():10048 · si_split_adjust():10057 · _anchor_curve():10100 · si_fill():10112

## mock_data.py — 6.563 Zeilen · DATA_VERSION 5.52
Daten: Yahoo / SEC / FINRA mit Cache, Testdaten ohne Internet
- L59 Önbellek: _degraded():61 · _ttl_cache():78 · _pmap():103 · _num():112 · _g():120
- L129 Sembol evreni: _build_names():294 · company_name():318 · company_sector():322 · logo_url():326 · logo_state():341 · _logo_probe():349 · logo_check():368 · _logo_pool():384 · _seed():392
- L397 Sentetik (mock) fiyat — yalnızca bilinen semboller, veri gelmezse: _syn_vol():409 · _synth():421
- L444 Düşük seviye çekiciler: _clean_ohlc():446 · _split_batch():466 · _download():493 · _batch_short():507 · _batch_long():512 · _split_map():516 · _div_map():526 · get_history_max():539 · get_history():556 · get_ohlc():575 · _synth_intraday():587 · get_intraday():618 · get_live_tail():646 · add_emas():686
- L695 Fiyat özetleri (toplu): _ts_in():707 · us_hours():717 · _prev_session():735 · _et_min_de():745 · ext_window():752 · live_window():770 · live_merge():786 · us_regular_open():813 · ext_eligible():820 · market_phase():829 · _ext_phase_of():848 · _batch_ext():868 · _batch_ext5():875 · _ext_pick():881 · get_ext_quotes():953 · _ext_raw():987 · get_ext():1005 · live_detail():1026 · get_quotes():1035 · _batch_live():1068 · get_live_quotes():1072 · get_quote():1098 · _mock_index_item():1109 · get_index_summary():1118
- L1137 Şirket / sembol detayı: _fi_get():1139 · _ts():1155 · _type_desc():1168 · _real_detail():1175 · _mock_detail():1249 · get_company_detail():1282
- L1295 Haberler (gerçek: yfinance) + başlık duyarlılığı: _sentiment():1304 · _age():1309 · _thumb_url():1320 · _parse_news_item():1331 · get_company_news():1366 · get_watchlist_news():1382 · _search_news():1396 · _top_score():1431 · _top_pick():1439 · get_forex_news():1459
- L1506 Ekonomik takvim (ForexFactory haftalık JSON → TradingEconomics → mock): tr_date_label():1528 · _calendar_all():1533 · _cal_tokens():1610 · cal_num():1617 · cal_eval():1630 · _tv_fmt():1644 · _tv_calendar():1659 · _attach_actuals():1694 · get_calendar_rows():1733
- L1782 Makro şerit, pariteler: _series_or_synth():1784 · get_macro_strip():1792 · fx_all():1814 · fx_pairs():1818 · fx_pair_for_symbol():1822 · fx_symbol():1827 · fx_meta():1831 · get_fx_list():1838 · get_fx_history():1850
- L1858 Sektörler: günlük performans, aylık performans, şirket ısı haritası: sector_by_etf():1860 · get_sector_performance():1864 · get_sector_month_perf():1871 · get_sector_constituents():1886
- L1901 Swing tarayıcı evreni + bilanço takvimi: get_universe_history():1904 · get_earnings_map():1923 · earnings_days():1943
- L1955 Top movers / losers (Yahoo tarayıcıları): _screen_quotes():1957 · _fallback_movers():1970 · get_top_movers():1977 · get_top_losers():1989 · _mv_queries():2016 · _mv_screen():2039 · _mv_trending():2059 · mv_region():2075 · _mv_row():2085 · _mv_fill_ext():2114 · _mv_mock_pool():2165 · get_mover_pool():2183 · mv_default_session():2213 · mv_live():2220 · rank_movers():2239 · get_movers():2270
- L2282 v5.3 — Bilanço takvimine her zaman eklenen büyük şirketler: earn_focus():2289
- L2296 Yaklaşan IPO'lar: _mock_ipos():2298 · get_upcoming_ipos():2312
- L2389 Fear & Greed (CNN): _fg_label():2391 · get_fear_greed():2410
- L2432 Ucuz şirketler (PEG / Forward PE) — Yahoo "undervalued_large_caps": get_value_stocks():2435
- L2493 Sembol arama (yerel + Yahoo Search): _local_type():2499 · search_symbols():2514
- L2544 Teşhis: get_data_health():2547 · _num_money():2576 · _nasdaq_screener():2592 · _snapshot_fallback():2607 · get_market_snapshot():2627 · get_daily_batch():2659 · get_intraday_batch():2680 · _rss_fetch():2709 · _rss_to_items():2741 · _yahoo_rss():2770 · _google_rss():2779 · _dedupe_news():2787
- L2798 v3.3 — Finansal tablolar, analist tahminleri ve rakip listesi: _clean_stmt():2800 · get_statements():2816 · _fiscal_year0():2835 · _pct_val():2848 · get_analyst():2856 · get_dividends():3021 · _div_disk():3071 · _yh_chart_month():3102 · get_yield_px():3130 · get_risk_free():3159 · peer_group():3173 · is_cyclical_industry():3181 · peer_universe():3186 · peer_source():3212 · get_peers():3226 · usd_rate():3259 · _okv():3296 · _info_safe():3304 · _px_for():3325 · _snap_cap():3342 · _val_from_info():3354 · _val_fill():3399 · get_valuation():3484 · _val_alt():3523 · _val_empty():3575 · _val_disk():3580 · peer_refill():3603 · get_valuations():3632 · sec_ua():3682 · sec_status():3686 · _sec_down():3691 · _sec_get():3697 · sec_pack():3721 · sec_unpack():3728 · _sec_mirror():3736 · sec_mirror():3748 · _sec_cik_map():3757 · sec_cik():3772 · _sec_filings():3782 · _local():3799 · sec_parse_instance():3803 · sec_parse_labels():3843 · _humanize():3877 · _sec_label():3889 · _days():3900 · sec_revenue_breakdown():3907 · sec_kpis():3978 · _sec_folder():4042 · _sec_filing_data():4047 · get_revenue_breakdown():4074 · _rev_breakdown_direct():4093
- L4145 v3.8 — Çeyrek verileri: raporlanan çeyrekler + analistlerin çeyrek tahminleri (0q, +1q): get_quarterly():4148
- L4248 v3.9 — Analist görüşleri ve beklentiler · çeyrek finansallar (SEC companyfacts + Yahoo): get_analyst_detail():4251 · _sec_instant_series():4392 · _sec_periods():4440 · get_sec_quarterly():4454 · _sec_facts_pack():4485 · get_av_quarterly():4553 · get_yf_quarterly_fin():4596 · _f_or_none():4650 · us_today():4655 · _nasdaq_earn_day():4659 · _finnhub_earn():4700 · earnings_week_start():4722 · get_earnings_week():4732 · _earn_scan():4751 · _yf_earn_dates():4763 · earnings_verdict():4785 · _earnings_info():4795 · get_earnings_info():4932 · uw_token():4972 · uw_status():4976 · _uw_get():4980 · get_uw_darkpool():5005 · text_sentiment():5099 · _mentions():5122 · _reddit_token():5139 · _reddit_posts():5156 · get_reddit_trending():5194 · _stocktwits():5218 · x_token():5247 · _gate_ok():5256 · _gate_fail():5261 · _gate_ok_reset():5268 · _gate_msg():5272 · _x_posts():5280 · finnhub_key():5315 · _finnhub_social():5319 · _score_posts():5371 · sentiment_label():5393 · hype_level():5399 · _social_sentiment():5414 · get_sentiment():5514 · sentiment_reset():5532 · news_text_score():5608 · news_type():5622 · _nitem():5634 · alphavantage_key():5646 · brave_key():5650 · _rss_news():5654 · _gated():5670 · _news_google():5688 · _news_yahoo():5694 · _news_sa():5699 · _news_nasdaq():5704 · _news_finnhub():5708 · _news_av():5729 · _brave_get():5763 · _brave_ts():5768 · _news_brave():5784 · _x_web():5800 · _sec_8k():5824 · get_wsb_top():5870 · get_stocktwits_trending():5889 · _news_scan():5908 · _news_pulse():5951 · get_news_pulse():5995 · _rate_score():6014 · hype_index():6019 · overall_sentiment():6092 · get_market_pulse():6107 · market_pulse_reset():6126 · _sec_ttm():6144 · _sec_annual():6184 · get_latest_basis():6198
- L6267 v5.13 — Long Term: Halbleiter-Kurse (PHLX SOX) und Short Interest (FINRA): get_semis_price():6312 · _finra_sym():6329 · finra_rows():6333 · _finra_si():6351 · get_share_profile():6381 · si_settlements():6430 · _mock_si():6445 · get_short_interest():6462 · si_schedule():6495
- L6508 v5.16 — Long Term: CBOE Volatility Index (VIX) · 1D / 5D / 1M / 6M / YTD / 1Y / 5Y / Max: _mock_vix_daily():6513 · _mock_vix_bars():6532 · get_vix():6551

## chart.py — 3.508 Zeilen · CHART_VERSION 5.52 · UI_VERSION 5.52
Chart-Komponente (pulse_chart), Browser-Sicherung (Vault), Long-Term-Grafiken
- L1 Anfang: norm_tf():61 · tf_name():68 · tf_short():72 · is_intraday():76 · interval_list():80 · _color():112 · merge_cfg():117 · _to_4h():172 · _resample():193 · _to_weekly():202 · _to_monthly():206 · norm_lb():236 · lb_days():240 · _intraday_period():250 · lookback_start():260 · visible_bars():276 · chart_data():290 · lookback_note():317 · _ser():337 · build_payload():350 · key_zones():445 · data_token():466 · frontend_version():481 · _component():493 · missing_frontend():502 · _ver_tuple():850 · _list_version():858 · list_versions():863 · _list_component():875 · list_available():903 · sortable_list():907 · _macro_html():1067 · _macro_version():1074 · macro_versions():1079 · _macro_component():1092
- L1124 v5.12 — Browser-Sicherung (localStorage): _vault_component():1166 · vault():1180
- L1195 v5.36 — Markets: mechanische 4-in-1 Weltzeituhr (London · Tokio · New York · Frankfurt): _clock_component():1806 · world_clock():1820
- L1838 v5.44 — Session & Liquidity Radar (Markets, rechte Spalte neben der ausgeklappten Uhr): _radar_component():1940 · session_radar():1954
- L1966 v5.13 — Long Term: Halbleiter-Chart (Kurs vs. Forward EPS) und Short-Interest-Chart (3 Tabs): _lt_fill():2680 · semis_html():2685 · si_html():2690 · _ms_lt():2696 · _lt_ser():2704 · vix_data():2709 · vix_html():2756 · econ_html():3354 · _nokbd_sel():3427 · macro_available():3434 · macro_map():3438 · render_chart():3448 · check_alerts():3472 · alert_text():3506

## macro.py — 1.053 Zeilen · MACRO_VERSION 5.52
Makro-Modul (pulse_macro)
- L1 Anfang: _parse_countries():277 · flag_emoji():302 · _now():315 · _num():319 · period_end():329 · period_label():357 · age_days():377 · _shift_months():387 · _get():404 · _code():423 · parse_sdmx():428 · _parse_sdmx_xml():455 · _pkey():488 · parse_imf():500 · fetch_imf():518 · parse_bis():546 · fetch_bis():578 · _oecd_pref():606 · parse_oecd():636 · _oecd_dims_from_structure():691 · _oecd_try():701 · fetch_oecd():709 · parse_wb():746 · fetch_wb():760 · merge():793 · build_payload():805 · _snap_path():852 · load_snapshot():856 · save_snapshot():865 · _count():877 · refresh():881 · _usable():928 · _set_snap():932 · _bg_refresh():938 · start_refresh():951 · get_macro():962 · is_loading():998 · reset_cache():1003 · fmt_pct():1011 · top():1015 · profile():1024 · bin_index():1040 · status_text():1047

## econ.py — 1.116 Zeilen · ECON_VERSION 5.52
Macro & Economic Data (Markets, unter der Global-Macro-Karte): FRED / OECD / IMF / ECB / Weltbank
- L1 Anfang: _s():91 · _rec():102 · _now():243 · _num():247 · _rnd():257 · _headers():261 · _get():266 · _post():277 · _note():294 · _get_retry():298 · set_keys():309 · _mdate():321 · _period_to_date():325 · _sdmx_rows():337 · _series():349 · _is_quarterly():355 · parse_oecd():367 · fetch_oecd():402 · parse_oecd_q():443 · parse_bls():482 · parse_dbnomics():507 · fetch_bls():527 · parse_bea():555 · fetch_bea():582 · parse_gh():604 · fetch_gh():626 · _wb_rows():646 · parse_wb_latest():654 · parse_wb_gold():669 · fetch_wb():692 · fetch_ecb():710 · _gidx():732 · _qidx():736 · transform():740 · encode():764 · _raw_of():776 · resolve():797 · _cinfo():825 · _g20():830 · xbars():834 · _qlab():874 · heat():878 · meta():903 · build_payload():908 · _snap_path():953 · load_snapshot():957 · save_snapshot():966 · _usable():978 · refresh():982 · _set_snap():1024 · _bg_refresh():1030 · start_refresh():1043 · _due():1053 · get_econ():1066 · is_loading():1108 · reset_cache():1113

## worker.py — 150 Zeilen · WORKER_VERSION 5.52
24/7-Worker für einen PC / VPS (Shared mode)
- L1 Anfang: _load_secrets():42 · configure():63 · status_line():88 · main():97

## broker.py — 184 Zeilen · BROKER_VERSION 5.52
Broker-Anbindung
- L1 Anfang: cfg():34 · enabled():53 · kill_switch():58 · ib_contract_spec():62 · _log():76 · _count_ok():86 · _ib():97 · _ib_place():116 · mirror():131 · install():177

## backtest_app.py — 898 Zeilen
Backtest Lab — eigene Streamlit-App (Oberfläche); Rechnen in btlab/
- L1 Anfang: _btlab_hot_reload():27
- L125 Speicher, Daten, Zugang: _secret():126 · get_store():136 · _store_for():143 · _pending_local():150 · local_copy_box():161 · _yahoo():182 · CachedYahoo [class]:186 · get_source():196 · _intraday():204 · CachedIntraday [class]:209 · get_intraday():232 · gate():239
- L253 Formatierung: fmt():254 · cls():266 · badge():276
- L282 Formular: _opt():283 · _decimals():290 · group_inputs():295 · form():320 · _load_rec_cached():441 · load_rec():446 · ledger_df():452
- L460 Ergebnisse: metrics_table():461 · equity_chart():488 · dd_chart():500 · regime_tables():514 · trade_log():564 · hold_tab():585 · _chart_payload():639 · chart_tab():643 · model_note():671 · show_result():696 · run_now():791 · intro():808 · history_view():827 · run_picker():845 · main():872

## btlab/config.py — 619 Zeilen
Backtest Lab: Einstellungen, Optionen, Ein-Änderung-Regel (diff)
- L1 Anfang: _c():43 · _n():48 · _i():53
- L57 strateji parametreleri (engine sınırlarıyla aynı)
- L164 filtreler
- L231 çıkışlar: strat_label():343 · spec_of():347 · field():351 · is_crypto():361 · visible():369 · _cast():388 · _num():404 · norm_group():412 · _compat():432 · default_cfg():464 · normalize():474 · clean_tickers():498 · flatten():507 · diff():520 · primary():531 · describe():551 · nice_key():559 · fmt_num():565 · nice_val():572 · cfg_hash():590 · _active():595 · summary():608

## btlab/universe.py — 193 Zeilen
Backtest Lab: Universen (S&P 500 / Nasdaq-100 historisch, Russell 2000, Krypto, eigene Liste)
- L1 Anfang: yahoo_sym():39 · _get():43 · _flat_cols():50 · parse_constituents():56 · parse_changes():63 · reconstruct():82 · is_member():97 · parse_iwm():107 · _cached():121 · resolve():130 · _done():188

## btlab/data.py — 298 Zeilen
Backtest Lab: Kursdaten (Yahoo / Pickle), Fingerabdruck
- L1 Anfang: clean():16 · PickleSource [class]:37 · YahooSource [class]:69
- L108 v1.6: gün içi mumlar (kripto): clean_intraday():117 · IntradaySource [class]:137 · PickleIntraday [class]:255 · fingerprint():277 · calendar():286 · realized_vol():295

## btlab/strategies.py — 498 Zeilen
Backtest Lab: Signale 1:1 aus engine.py (Gen.at), Pattern breakout (AIGen)
- L1 Anfang: timeframe():27 · variants():35 · strat_params():44 · make():80 · _Base [class]:86 · Gen [class]:138 · AIGen [class]:397 · ichimoku_tv():450 · tv_tag():465 · asof_true():469 · plan():477

## btlab/exits.py — 403 Zeilen
Backtest Lab: Ausstiegsmotor (Strategie-Standard + Stop / Ziel / Trailing / Zeit)
- L1 Anfang: _ok():29 · simulate():33 · _cloud_shown():289 · _cloud_stop_name():312 · _g():335 · _trail_name():342 · why_text():368

## btlab/filters.py — 195 Zeilen
Backtest Lab: Marktregime (nur Vergangenheitsdaten) und Einstiegsfilter
- L1 Anfang: hysteresis():16 · Market [class]:33 · allow():128 · vol_scale():188

## btlab/sim.py — 600 Zeilen
Backtest Lab: ein Lauf (Universum → Daten → Signale → Filter → Ausstieg → Kennzahlen → Regime)
- L1 Anfang: _gen():35 · warm_bars():52 · mday():59 · _sig_daily():64 · _noop():70 · run():74 · _intra_warn():320 · _realized_vol():337 · _sizing_run():343 · _side_kpis():351 · _mark_taken():363 · _vol_at():369 · _rank_inputs():376 · _rank_cv():382 · _when():394 · _trade():398 · trades_frame():519 · _checks():526 · _warnings():555 · _seal():567 · verdict():579

## btlab/metrics.py — 423 Zeilen
Backtest Lab: Kennzahlen, Portfoliomodell, Deflated Sharpe
- L1 Anfang: norm_cdf():23 · norm_ppf():27 · _live():55 · _gross():62 · daily_book():74 · _unit_path():124 · _num():152 · rank_day():160 · risk_returns():185 · _ret_path():241 · vol_returns():270 · side_returns():332 · returns():351 · kpis():356 · exposure():390 · deflated_sharpe():409

## btlab/regime.py — 232 Zeilen
Backtest Lab: Regime-Analyse, Ex-post-Bärenphasen, Vorschläge (je eine Änderung)
- L1 Anfang: expost_phases():20 · detection_lag():51 · _pf():65 · matrix():70 · gap_stats():94 · _row():111 · suggestions():118 · bull_bear_table():221

## btlab/checks.py — 171 Zeilen
Backtest Lab: Lookahead-Test (abgeschnittene Daten), Ausführung, Daten, Stichprobe
- L1 Anfang: _same():19 · lookahead_signals():32 · _brief():62 · lookahead_market():69 · execution():99 · data_quality():140 · sample_size():155 · market_builder():162

## btlab/chartdata.py — 474 Zeilen
Backtest Lab: Trade-Chart-Daten (Indikatoren, Filterstreifen, Trades, Stop-Verlauf) → assets/
- L1 Anfang: _fin():31 · _r():38 · _s():42 · _Win [class]:47 · _labels():77 · _stock_state():84 · _decimals():95 · _indicators():100 · _shapes():212 · _bar_ts():246 · build():253 · chart_height():456 · html():461 · frame_height():471

## btlab/store.py — 396 Zeilen
Backtest Lab: Speicher (lokal / GitHub btlab/), ledger.csv, LAB_NOTES.md
- L1 Anfang: _jsonable():30 · ledger_row():47 · _csv():68 · _dev_only():72 · hold_bytes():79 · hold_load():89 · _Base [class]:97 · LocalStore [class]:189 · GitHubStore [class]:217 · pending_runs():288 · copy_runs():295 · _f():329 · _num():341 · hold_txt():349 · _effect():358 · notes():368

## btlab/cli.py — 144 Zeilen
Backtest Lab: Kommandozeile für Claude
- L1 Anfang: _store():24 · _set():38 · main():53

