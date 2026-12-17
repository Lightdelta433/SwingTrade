# Pulse — Code-Karte (automatisch erzeugt)

Erzeugt mit `python tools/codemap.py`. Zeilennummern gelten genau für diesen Stand — nach jeder Änderung neu erzeugen.

So benutzen: Erst hier die Stelle suchen, dann gezielt lesen (`grep -n`, `sed -n 'A,Bp'`). Ganze Dateien nicht komplett lesen.

## app.py — 14.976 Zeilen · APP_VERSION 5.64
Streamlit-Oberfläche: Seiten, Panels, Bots, Login, Profil, Browser-Sicherung
Seiten (main): Markets → render_piyasalar · Valuation → render_value · Long Term → render_longterm · Short Term → render_short · Demo → render_demo · Backtest → render_backtest · Forex & News → render_forex
- L1 Anfang: _mod_versions():82 · _reload_lock():89 · _stale_opt():94
- L136 Ayarlar (Streamlit Secrets / ortam değişkenleri) → backend + veri katmanı: _sec():138 · _boot_config():151 · _monitor_boot():189
- L197 Tasarım sabitleri
- L245 Streamlit sürüm uyumluluğu (use_container_width → width="stretch"): _wkw():250 · _light_fig():262 · _time_x():276 · _smooth_pan():294 · plot():314 · picked_x():327 · table():342 · button():346 · toggle():350 · lmap():377 · H():382 · _ai_cap_add():400
- L413 Kalıcı durum (link tıklamalarında kaybolmasın) + query param: _store():419 · _qp():472 · _pl_v514():496 · _profile_of_session():514 · _profile_load():545 · _save_state():585 · link():680 · _consume():686 · anchor():707 · reorder_merge():715 · apply_move():727 · move_item():748
- L810 Biçim yardımcıları: safe_url():812 · esc():817 · tr():822 · pct():832 · chg():842 · ext_html():853 · ext_text():859 · ext_row():864 · px_when():869 · pdec():883 · money():893 · big():901 · col():914 · _av_ini():921 · avatar():926 · svg_spark():950 · src_chip():965 · badge():973 · seg():977 · step_head():1002
- L1008 Stil
- L2177 Grafikler: _layout():2179 · _rangebreaks():2189 · handle_chart_event():2219 · apply_pending_tf():2247 · render_big_chart():2256 · candle_label():2285 · price_chart():2293 · compute_tech():2326 · gauge():2352 · pivots():2367
- L2376 Üst bar + arama: render_search():2404 · theme_vars():2532 · theme_css():2546 · panel():2564 · notes_body():2570 · _notify_save():2602 · notify_settings():2617 · notify_pull():2707 · _pulse_live_impl():2744 · _tail_open():2766 · _chart_tail_body():2781 · account_body():2804 · render_sidebar():2855 · _ibkr_card():2887 · render_header():2929 · health_panel():2955
- L2972 BÖLÜM: PİYASALAR: range_controls():2974 · period_stats():2989
- L3004 v4.0 — Bilanço (earnings): şirket özetindeki kart + haftalık takvim: _eday():3010 · _est_snapshot():3017 · earnings_card():3025 · _ecal_item():3128 · _ecal_slot():3159 · render_earnings_week():3171 · _next_earn_txt():3238 · render_chart_panel():3252 · grade_color():3342 · _grade_cached():3356 · _toggle_ind():3360 · render_tech():3365 · render_sr():3474 · news_link():3507 · news_rows():3516
- L3539 v4.8 — izleme listelerinde özel sıralama (sürükle-bırak + ↑ / ↓), kalıcı: av_parts():3541 · list_event():3557 · _wl_set():3568 · watch_list_ui():3577 · _wl_resolve():3614 · _wl_pick():3637 · _wl_label():3653 · render_watchlist_compact():3658 · squarify():3708 · html_treemap():3751 · heat_color():3773 · render_sector_block():3778 · render_sector_map():3796 · _mv_cap_txt():3830 · _ipo_clean():3840 · _ipo_watch():3867 · render_movers():3884 · _toggle_wc():3969 · _world_clock_body():3974 · render_world_clock_block():3994 · _macro_fallback():4015 · _macro_section():4033 · _econ_section():4075 · _econ_mp():4098 · _econ_render():4105 · _econ_poll_impl():4122 · render_piyasalar():4146
- L4226 BÖLÜM: DEĞER ANALİZİ: _fill_self_vals():4228 · value_bundle():4285 · _pe_hist():4403 · _eps_last_chain():4424 · vp_state():4474 · vp_kwargs():4555 · build_path():4585 · _vg_changed():4598 · _vg_reset():4614 · render_basis():4624 · value_cfg():4660 · _model_kwargs():4769 · fin_bar_chart():4773 · rgba():4791 · _clean():4799 · bar_fig():4803 · line_fig():4834 · eps_proj_fig():4854 · _scatter_pts():4884 · peer_scatter():4897 · fair_path_chart():4961 · quarter_bar_fig():5050 · _src_badge():5087 · render_quarters():5099 · _cell():5207 · _nm():5229 · _vmark():5234 · render_value():5245 · _vwave_svg():5309 · _vname_html():5329 · _brand_color():5341 · _full_name():5357 · render_value_head():5369 · _qv():5465
- L5477 v4.1 çeyrek sonuçları (çok yıllı grafik): quarter_rows():5488 · quarters_fig():5494 · _fy_tag():5548 · render_fund_quarters():5553 · _quarter_table():5612 · render_analyst_panel():5670 · _an_rating():5696 · _an_gauge():5704 · _an_chip():5728 · _an_cards():5735
- L5845 v4.2 Fundamentals: çeyrek detayı (drill-down): _fd_key():5876 · _fd_close():5880 · _fd_year_cb():5890 · _fd_cat_cb():5900 · _fd_chg():5906 · fd_fig():5918 · render_fund_drill():5965 · render_value_fundamentals():6115 · _sc_chg():6190 · _fund_rest():6196 · fmt_count():6262 · _fy_label():6275 · render_revenue_mix():6282
- L6378 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) · Short Interest (FINRA): _lt_colors():6383 · _ms():6396 · _rnd():6404 · render_lt_semis():6412 · _si_options():6441 · _si_label():6451 · _si_fmt_sh():6456 · si_data():6464 · render_lt_short():6492 · render_lt_vix():6555 · _quote_box():6569 · render_lt_quote():6577 · render_longterm():6587
- L6656 BÖLÜM: SHORT TERM (Swing & Kısa Vade): run_scan():6659 · get_regime():6672 · _flt_reset():6683 · cond_editor():6692 · render_filter_editor():6717
- L6748 kayıtlı filtreler: flt_snapshot():6749 · apply_pending_filter():6756 · render_saved_filters():6776 · _seed_journal():6837 · opp_chart():6850
- L6870 YAPAY ZEKA TRADE FIRSATLARI: _pl():6890 · _plf():6894 · st_overlay():6899 · _bar_date():6981 · render_flow_box():6988 · _sbar():7065 · render_market_pulse():7071 · render_sentiment_box():7144 · _pulse_section():7254 · strat_legend():7264 · render_st_focus():7286 · state_style():7364
- L7382 v5.58 — Backtest-Regeln 2026/27 (Auswertung von 11 Studien) · nur Scanner, Plan und Journal; Bots unverändert: bt26_context():7489 · bt26_session():7501 · bt26_counts():7511 · bt26_count_line():7520 · bt26_tag():7532 · bt26_detail_html():7542 · render_bt_lessons():7561
- L7619 YAPAY ZEKA TRADE FIRSATLARI (devamı): tarama + liste: ai_token():7620 · run_ai_scan():7627 · run_strat_scan():7705 · run_ichi_scan():7742 · ai_chart():7778 · push_notes():7805 · strat_steps_html():7848 · conf_checks_html():7859 · render_ai_opps():7884 · _live_pc():8081 · _side_chip():8089 · _side_cell():8100 · render_ai_detail():8105
- L8209 v4.3 — Demo hesabı (kâğıt işlem) + otomatik işlem botları: _me():8220 · toast_later():8225 · flush_toasts():8230 · orders_check():8235 · _demo_sig():8251 · _orders_live_impl():8260 · demo_state():8287 · demo_resolve():8297 · demo_order():8317 · demo_limit():8370 · _log_col():8382 · _demo_actions():8388 · alloc_html():8454 · bot_profit_fig():8471 · _bot_when():8495 · _bots_body():8502 · render_bots_section():8647 · render_demo():8659 · px_step():8669 · result_line():8683 · sltp_inputs():8694 · _next_tp():8754 · orders_editor():8760 · _acct_opt():8806 · _demo_acc_cb():8810 · render_demo_accounts():8817 · _demo_create_form():8845 · _demo_manage():8872 · rc_resolve():8945 · rc_options():8964 · _san():8973 · _is_frac():8977 · risk_size():8982 · render_risk_calc():9005 · breach_html():9122 · _guard_keys():9138 · _guard_cb():9143 · pl_b():9156 · render_risk_panel():9169 · render_pending():9258 · _render_demo_body():9334
- L9688 v5.8 — ÇOKLU İNDİKATÖR UYUMSUZLUĞU · PAIR LAB · MOMENTUM ROTASYONU: div_params():9694 · div_settings_ui():9705 · div_guide_html():9760 · div_breakdown_html():9777 · _yf_period():9812
- L9818 Pair Lab: pl_cfg():9825 · pl_pairs():9832 · run_pair_lab():9845 · run_pair_detail():9872 · _pl_token():9884 · _pl_run_cb():9888 · _pl_to_bot_cb():9895 · _pl_kpi_row():9902 · render_pair_lab():9923 · render_pair_detail():10071
- L10149 Momentum rotation: ro_cfg():10154 · ro_universe():10163 · run_rotation():10170 · _ro_to_bot_cb():10187 · render_rotation():10192 · _worker_chip():10336 · _bot_uni_txt():10348 · _bot_size_txt():10355 · _bot_extra_html():10363 · _bot_auto_name():10421 · _bot_size_box():10432 · _flt_card():10440 · render_bot_form():10455 · _bot_form_special():10555 · _bot_add():10625 · render_short():10636 · render_own_filter():10666 · render_journal():10864
- L10924 BÖLÜM: BACKTEST (Strateji Laboratuvarı): bt_symbol():10929 · _bt_quick_pick():10938 · _data_token():10944 · bt_cfg():10952 · _bt_xmin():10970 · _bt_reset():10976 · _bt_load():10986 · run_backtest():11019 · _bt_custom_rules():11040 · _bt_strategy_rules():11114 · _bt_strat_cb():11226 · _ichi_preset_cb():11233 · _bt_settings():11248 · _kpi():11307 · _bt_results():11312 · render_backtest():11556
- L11594 BÖLÜM: FOREX & HABERLER: _cal_sync():11599 · _cal_set():11603 · cal_currency_picker():11609 · render_calendar():11635 · render_forex():11710
- L11844 AKIŞ
- L11847 GİRİŞ EKRANI (Pulse — App Entry tasarımı) · şimdilik her e-posta / şifre kabul edilir: _ecss():11863 · _eb_wave():11997 · _entry_bg():12003 · _pw_norm():12040 · _pw_hash():12044 · _pw_check_raw():12050 · _pw_check():12061 · _same():12075 · _norm_email():12079 · _rec():12083 · _users_of():12089 · auth_store():12101 · auth_load():12132 · auth_user():12141 · _auth_write():12147 · auth_upsert():12167 · auth_remove():12189 · auth_save():12196 · owner_key():12201 · _temp_password():12209 · secrets_snippet():12213 · _auth_guard():12225 · _auth_locked():12230 · _auth_fail():12241 · _client_tag():12245 · auth_valid():12255 · is_owner():12276 · _sign_in():12280 · _auth_header():12338 · _auth_msg():12345 · _set_mode():12351 · _btn_link():12358 · _mask_email():12362 · _send_code():12367 · _where_hint():12388 · render_auth():12399 · _render_reset():12534 · _mail_temp_pw():12664 · users_admin():12678 · setup_status():12730 · imprint_html():12785 · render_footer():12831
- L12869 v5.12 — Dauerhaft speichern: Server (+ GitHub-Datenspeicher) und Browser-Sicherung: _vault_ns():12874 · _vault_when():12878 · _vault_sum_txt():12886 · _vault_check():12892 · browser_vault():12927 · render_vault_prompt():12968 · storage_line_html():13003 · _fx_loader():13173
- L13192 v5.59 — Pulse AI asistanı: sol menüden açılan panel (ai_help.py: Gemini → Groq → OpenRouter → sözlük): ai_note():13245 · _ai_strat_name():13253 · _ai_bot_kb():13263 · _ai_knowledge():13278 · _ai_looking():13292 · _ai_words():13321 · _ai_screen():13334 · _ai_chips():13381 · _ai_open():13408 · _ai_toggle():13414 · _ai_close():13418 · _ai_chip_cb():13422 · ai_explain():13429 · render_ai_launcher():13523 · _ai_md():13535 · _ai_msgs_html():13554 · ai_panel():13567 · main():13622 · _mon():13676 · vtype_choice():13683 · checks_html():13702 · cycle_fig():13714 · _eq_prices():13745 · _demo_eq_series():13759 · yield_fig():13772 · debt_fig():13836 · timing_html():13854 · fair_value_html():13893 · _divst_live():13945 · _div_card():13973 · render_value_model():13988 · render_model_drivers():14120 · render_value_future():14200 · _dcf_ok():14473 · _fcf_line():14478 · _dcf_card():14498 · _value_future_tail():14546 · parse_peers():14569 · render_peer_editor():14578 · _quote_card():14618 · _is_fin():14643 · render_value_peers():14652 · render_value_cycle():14802 · render_value_quality():14921

## backend.py — 3.401 Zeilen · BACKEND_VERSION 5.65
Speicher (lokal / GitHub [pulse_store]), Logins, Profile, Demo-Konten, Bots, Monitor, Mails
- L1 Anfang: _flock():58 · _FileLock [class]:83 · configure():122
- L132 1) Kalıcı depo: store_mode():138 · store_status():143 · _gh():149 · _local_path():160 · _local_read():164 · _local_mtime():172 · _local_write():181 · _kv_load():197 · kv_get():234 · kv_loaded():249 · _gh_put():258 · _push_one():284 · kv_put():308 · kv_flush():333 · kv_flush_async():343
- L355 2) E-posta (SMTP · Gmail uygulama şifresi): mail_ready():357 · send_mail():362 · otp_issue():399 · otp_cancel():415 · otp_check():420
- L439 3) Push (ntfy): new_topic():441 · push_server():445 · send_push():449
- L470 Kullanıcı profilleri (izleme listesi, alarmlar, bildirim ayarları …): notify_prefs():477 · profiles():487 · profile_get():491 · profile_put():495 · profile_remove():510
- L518 v5.13 — Short-Interest-Verlauf dauerhaft (Long Term): si_merge():528
- L575 Bildirim kutusu + gönderim: _state():581 · _state_save():589 · _inbox_box():595 · inbox_since():603 · deliver():608 · notify_once():647
- L658 4) İzleyici: _fmt():665 · _money():672 · alert_hit():687 · check_prices():708 · earnings_summary():739 · check_earnings():772 · check_macro():842 · _engine():890 · inst_ccy():895 · fx_mult():911 · demo_new():926 · demo_clean_name():935 · _demo_all():941 · _demo_user():946 · _bot_v514():981 · _bot_v515():1007 · demo_user():1019
- L1024 v5.12 — Browser-Sicherung (localStorage): server_blank():1034 · _acct_pristine():1043 · demo_blankish():1052 · backup_weight():1063 · profile_weight():1072 · user_gen():1079 · _server_copy():1085 · _backup_trim():1095 · backup_blob():1105 · _email_h():1121 · backup_summary():1125 · server_summary():1134 · backup_check():1140 · backup_restore():1172 · demo_accounts():1194 · _demo_save_user():1208 · demo_get():1218 · demo_put():1224 · demo_edit():1239 · _name_taken():1249 · demo_create():1254 · demo_switch():1275 · demo_rename():1287 · demo_delete():1302 · demo_reset():1320 · pos_orders():1342 · demo_set_orders():1349 · _apply_plan():1408 · demo_trade():1423 · demo_value():1500 · demo_equity_curve():1532 · demo_stats():1632 · demo_open_risk():1645 · guard_default():1664 · guard_cfg():1669 · guard_limit():1691 · guard_period_start():1699 · guard_status():1706 · guard_locked():1729 · guard_eval():1734 · guard_check():1762 · guard_set():1772 · pend_list():1825 · pend_syms():1829 · pend_add():1833 · pend_reserved():1889 · pend_free():1895 · pend_cancel():1900 · pend_hit():1912 · pend_check():1922 · sym_market():1993 · market_label():2006 · _fut_open():2010 · _day_hours():2024 · market_open():2036 · market_next_open():2049 · market_status():2075 · _eq_point():2090 · bot_new():2099 · rot_month():2140 · rot_due():2144 · bot_stats():2149 · us_session_open():2163 · _bars15():2168 · _real():2192
- L2196 v5.12 — Ichimoku-Stage + bestes Paar automatisch: ichi_auto_pick():2203 · _pairs_rank():2241 · pairs_auto_list():2270 · bots_collect():2295 · _bot_used():2543 · bots_apply():2556 · _leg_trade():2700 · _pairs_apply():2714 · _rot_apply():2841 · _exit_reason():2920 · trail_spec():2940 · has_orders():2951 · apply_exits():2958 · _live_hit():3011 · orders_tick():3047 · _run_hooks():3120 · bots_tick():3131 · _bots_tick_acct():3146 · check_buzz():3228 · monitor_tick():3268 · worker_beat():3305 · worker_info():3314 · run_worker():3321 · _loop():3353 · start_monitor():3381 · monitor_status():3395

## engine.py — 10.883 Zeilen · ENGINE_VERSION 5.65
Rechnen: Indikatoren, Muster, Strategien, Bot-Regeln, Backtests, Bewertung, Long-Term-Daten
- L29 Biçim yardımcısı (Türkçe sayı): fmt_num():31 · _last():48 · _ok():56
- L61 Temel indikatör serileri: sma():63 · ema():68 · rsi():73 · stoch_k():82 · williams_r():89 · cci():96 · mfi():104 · macd():114 · atr():120 · boll_pctb():128 · relvol():135 · pct_ret():140 · _bench_rs():144 · _const():152 · find_indicators():236 · fmt_ind_value():264
- L280 KOŞUL MOTORU: suggested_condition():312 · normalize_conds():317 · cond_text():342 · needed():347 · compute_series():356 · _rhs():369 · eval_series():375 · eval_last():398
- L424 SWING TARAYICI: classify_setup():431 · trade_levels():449 · _score():478 · scan():488
- L530 PİYASA REJİMİ: market_regime():532 · _extra_need():584 · describe():593 · _bt_finish():622 · backtest():671 · wavetrend():802 · nadaraya_watson():812 · pivot_points():832 · divergences():856 · ranked_sr_zones():892 · bollinger():950 · stoch():958 · adx():968 · supertrend():982 · vidya():1009 · volatility_stop():1050 · obv():1078
- L1085 Formasyon tespiti — klasik grafik formasyonları: _slope():1087 · chart_patterns():1096 · _f():1194 · _g_momentum():1198 · _g_form():1257 · _g_volume():1286 · _g_rr():1325 · _g_trend():1379 · _g_volat():1417 · grade():1456 · _grade_text():1498 · _fit():1542 · _state():1555 · _vol_x():1567 · _close_pos():1573 · setup_patterns():1579 · _touches():1733 · _touch_idx():1744 · _prior_trend():1755 · _st_done():1764 · _gp():1795 · _st_rect():1799 · _st_res():1854 · _seq():1910 · _st_tri():1926 · _env_line():1980 · _st_flag():1989 · _st_hs():2064 · st_patterns():2114 · st_geometry():2155
- L2168 v5.11 — mum formasyonları (bonus): candle_patterns():2178 · candles_for():2255 · candle_text():2260 · confirm_15m():2270 · swing_plan():2330 · ai_cfg():2416 · ai_regime():2427 · ai_prefilter():2449 · strat_universe():2478 · ai_evaluate():2496 · _day_chg():2555 · ai_fresh_breakout():2567 · ai_apply_15m():2578 · ai_summary():2592 · _row():2665 · _vals():2681 · _d():2695 · financials():2706 · extend_annual():2749 · cagr():2831 · yoy():2843 · sh_returns():2851 · fin_ratios():2893 · _share_chg():2923 · _money():2935 · _arrow():2946
- L2952 kalite skorları: piotroski():2953 · altman_z():2993 · consistency():3020
- L3053 değerleme: hist_eps_drop():3054 · value_path():3071 · value_sensitivity():3209 · dcf_start_fcf():3230 · dcf():3245 · reverse_dcf():3276 · pe_band():3299
- L3327 döngüsellik: _drawdowns():3328 · cyclicality():3353 · seasonality():3397 · _month_rets():3418 · seasonality_full():3430
- L3462 değer notu: _score_band():3468 · value_grade():3478
- L3571 grafik serileri: pe_series():3572 · pe_series_ttm():3593 · underwater():3644 · altman_contrib():3650 · _med():3716 · _pctl():3721 · _last_ok():3726 · _industry_type():3733 · class_metrics():3748 · _metric_scores():3776 · classify_company():3799
- L3868 iskonto oranı: capm():3869 · wacc_calc():3875 · _shares():3884 · _method():3891 · blend():3901 · _year_end_price():3961
- L3976 1) döngüsel & emtia: normalized_earnings():3977 · pb_roe():4012 · zigzag():4044 · _fy_end():4077 · cycle_timing():4089
- L4228 2) defansif: dividend_stats():4229 · ddm_two_stage():4290 · _trend():4303 · _row_check():4312 · defensive_models():4316 · _bn():4409
- L4419 3) büyüme teknolojisi: target_margin_dcf():4420 · reverse_target_dcf():4442 · ev_sales_regression():4463 · growth_models():4489 · recurring_checks():4548
- L4567 4) sermaye yoğun & donanım: roic_series():4568 · eva_value():4576 · hist_ev_ebitda():4596 · capital_models():4605 · cyclical_checks():4709
- L4737 v3.7 — yarım mum hacmi · fiyat boşlukları (gap) · grafik indikatörlerinin değerlendirmesi: bar_progress():4739 · vol_ratio():4784 · price_gaps():4795 · tf_kind():4836 · _ib_row():4845 · _slope_word():4849 · _ma_row():4857 · _rsi_row():4875 · _macd_row():4892 · _stoch_row():4910 · _boll_row():4926 · _dir_row():4951 · _adx_row():4966 · _vol_row():4979 · _atr_row():4995 · _wt_row():5007 · _nw_row():5023 · _zones_row():5039 · _div_row():5066 · _vwap_row():5081 · indicator_board():5108
- L5208 v3.8 — Çeyrek çeyrek patika: raporlanan / analist / model (yıllık tahminden dağıtılan): _q_ends():5213 · _spread():5218 · merge_quarters():5240 · quarter_path():5273
- L5409 v3.9 — Mali yıl → çeyrek finansallar (SEC dönemlerinden ya da Yahoo çeyreklerinden): _ts():5415 · sec_fy_ends():5424 · fiscal_quarters():5448 · _med_d():5620 · hist_rev_drop():5625 · hist_cagr():5636 · driver_hist():5644 · driver_trough():5736 · driver_margin_defaults():5744 · driver_defaults():5756 · driver_path():5782 · driver_sensitivity():5977 · setup_geometry():6003 · order_blocks():6079 · volume_spikes():6168 · bot_cfg():6243 · bot_signal_ai():6264 · bot_signal_filter():6308 · bot_slot():6330 · pair_slot():6338 · bot_size():6345 · bot_manage():6366 · ichi_bot_params():6519 · ichi_market_params():6524 · ichi_market_name():6533 · strat_params():6545 · strat_info():6582
- L6766 Doppelter Donchian: donchian_series():6767 · donchian_sim():6793 · _vx_at():6816 · strat_donchian():6828
- L6882 Flagge nach starkem Anstieg: _flag_at():6883 · strat_flag():6921
- L6974 Ichimoku (v5.1): ichimoku_series():6975 · ichi_kumo_ages():6992 · ichi_fresh_trigger():7008 · ichi_grade():7023 · ichi_age_text():7035 · _ichi_ok():7047 · _ichi_trend_ok():7057 · _ichi_bounce():7069 · _ichi_weekly_masks():7082 · _ichi_rule_masks():7105 · _ichi_rule_note():7121 · _ichi_classic():7135 · _ichi_staged_flags():7201 · _ichi_staged():7214 · strat_ichimoku():7296 · ichi_status():7324 · kijun_stop():7359 · cloud_stop():7375
- L7399 WaveTrend + Nadaraya-Watson (v5.1): nw_causal():7400 · wavetrend_series():7420 · _wt_cross_up():7431 · _wt_touch():7436 · _wt_sig_at():7440 · strat_wavetrend():7455
- L7499 plan, teyitler, skor: strat_plan():7500 · _weekly():7606 · _ck():7624 · check_15m():7633 · checks_score():7644 · strat_checks():7655 · _strat_score():7929 · strat_evaluate():7933 · strat_apply_15m():7963 · strat_summary():7975 · strat_fresh():8001 · bot_signal_strat():8013 · channel_stop():8085
- L8099 grafikte çizim: _steps():8100 · strategy_geometry():8110
- L8346 backtest: describe_strategy():8352 · _bt_ichi_staged():8399 · backtest_strategy():8524 · cmf():8769 · momentum():8778 · vw_macd():8783 · div_inds():8845 · div_ind_text():8851 · div_series():8862 · div_context():8896 · _div_at():8915 · div_scan():8984 · div_signal_at():8998 · div_pack():9018 · div_targets():9040 · _div_hit_rows():9054 · strat_divergence():9067 · div_many():9154 · div_ind_stats():9183 · pair_key():9303 · pair_parse():9307 · pair_cfg():9321 · eg_pvalue():9339 · _ols():9352 · adf_t():9362 · half_life():9382 · eg_test():9397 · _pair_idx():9411 · pair_frame():9420 · pair_zscore():9432 · pair_backtest():9462 · pair_verdict():9562 · pair_analyze():9593 · pair_rank_key():9627 · pair_signal_live():9636 · rot_cfg():9698 · rot_universe():9714 · rot_frame():9727 · rot_scores():9746 · rot_pick():9782 · _month_last():9799 · _rot_risk_on():9807 · rot_backtest():9817 · rot_rank():9908 · _first_ok():9956 · _clamp():9964 · _bitem():9968 · core_inputs():9973 · _mult():10062 · core_models():10077 · _in_band():10157 · merge_methods():10161 · value_label():10183
- L10195 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) und Short Interest: semis_ref():10238 · yoy_weekly():10249 · _nearest():10272 · si_frame():10283 · si_kpis():10340 · _ts_naive():10376 · _split_factor():10381 · si_split_adjust():10390 · _anchor_curve():10433 · si_fill():10445
- L10531 v5.58 — Backtest-Lehren 2026/27 für Short Term (Auswertung von 11 Studien, Dez. 2026): _closes():10563 · vol_regime():10571 · session_state():10616 · _et_index():10645 · c15_timing():10653 · bt26_plan():10693 · _bt_row():10723 · bt26_apply():10727

## mock_data.py — 6.730 Zeilen · DATA_VERSION 5.65
Daten: Yahoo / SEC / FINRA mit Cache, Testdaten ohne Internet
- L59 Önbellek: _degraded():61 · _ttl_cache():78 · _pmap():103 · _num():112 · _g():120
- L129 Sembol evreni: _build_names():294 · company_name():318 · company_sector():322 · logo_url():326 · logo_state():341 · _logo_probe():349 · logo_check():368 · _logo_pool():384 · _seed():392
- L397 Sentetik (mock) fiyat — yalnızca bilinen semboller, veri gelmezse: _syn_vol():409 · _synth():421
- L444 Düşük seviye çekiciler: _clean_ohlc():446 · _split_batch():466 · _download():493 · _batch_short():507 · _batch_long():512 · _split_map():516 · _div_map():526 · get_history_max():539 · get_history():556 · get_ohlc():575 · _synth_intraday():587 · get_intraday():618 · get_live_tail():646 · add_emas():686
- L695 Fiyat özetleri (toplu): _ts_in():707 · us_hours():717 · _prev_session():735 · _et_min_de():745 · ext_window():752 · live_window():770 · live_merge():786 · us_regular_open():813 · ext_eligible():820 · market_phase():829 · _ext_phase_of():848 · _batch_ext():868 · _batch_ext5():875 · _ext_pick():881 · get_ext_quotes():953 · _ext_raw():987 · get_ext():1005 · live_detail():1026 · binance_symbol():1045 · _utc_day():1052 · binance_daily():1060 · finnhub_quote():1087 · alt_quote():1112 · price_check():1118 · get_quotes():1131 · _batch_live():1174 · get_live_quotes():1178 · get_quote():1204 · _mock_index_item():1215 · get_index_summary():1224
- L1243 Şirket / sembol detayı: _fi_get():1245 · _ts():1261 · _type_desc():1274 · _real_detail():1281 · _mock_detail():1355 · get_company_detail():1388
- L1401 Haberler (gerçek: yfinance) + başlık duyarlılığı: _sentiment():1410 · _age():1415 · _thumb_url():1426 · _parse_news_item():1437 · get_company_news():1472 · get_watchlist_news():1488 · _search_news():1502 · _top_score():1537 · _top_pick():1545 · get_forex_news():1565
- L1612 Ekonomik takvim (ForexFactory haftalık JSON → TradingEconomics → mock): tr_date_label():1634 · _calendar_all():1639 · _cal_tokens():1716 · cal_num():1723 · cal_eval():1736 · _tv_fmt():1750 · _tv_calendar():1765 · _attach_actuals():1800 · get_calendar_rows():1839
- L1888 Makro şerit, pariteler: _series_or_synth():1890 · get_macro_strip():1898 · fx_all():1920 · fx_pairs():1924 · fx_pair_for_symbol():1928 · fx_symbol():1933 · fx_meta():1937 · get_fx_list():1944 · get_fx_history():1956
- L1964 Sektörler: günlük performans, aylık performans, şirket ısı haritası: sector_by_etf():1966 · get_sector_performance():1970 · get_sector_month_perf():1977 · get_sector_constituents():1992
- L2007 Swing tarayıcı evreni + bilanço takvimi: get_universe_history():2010 · get_earnings_map():2029 · earnings_days():2049
- L2061 Top movers / losers (Yahoo tarayıcıları): _screen_quotes():2063 · _fallback_movers():2076 · get_top_movers():2083 · get_top_losers():2095 · _mv_queries():2122 · _mv_screen():2145 · _mv_trending():2165 · mv_region():2181 · _mv_row():2191 · _mv_fill_ext():2220 · _mv_mock_pool():2271 · get_mover_pool():2289 · mv_default_session():2319 · mv_live():2326 · rank_movers():2345 · get_movers():2376
- L2388 v5.3 — Bilanço takvimine her zaman eklenen büyük şirketler: earn_focus():2395
- L2402 Yaklaşan IPO'lar: _mock_ipos():2404 · get_upcoming_ipos():2418
- L2495 Fear & Greed (CNN): _fg_label():2497 · get_fear_greed():2516
- L2538 Ucuz şirketler (PEG / Forward PE) — Yahoo "undervalued_large_caps": get_value_stocks():2541
- L2599 Sembol arama (yerel + Yahoo Search): _local_type():2605 · search_symbols():2620
- L2650 Teşhis: get_data_health():2653 · _num_money():2682 · _nasdaq_screener():2698 · _snapshot_fallback():2713 · get_market_snapshot():2733 · get_daily_batch():2765 · get_intraday_batch():2786 · _rss_fetch():2815 · _rss_to_items():2847 · _yahoo_rss():2876 · _google_rss():2885 · _dedupe_news():2893
- L2904 v3.3 — Finansal tablolar, analist tahminleri ve rakip listesi: _clean_stmt():2906 · get_statements():2922 · _fiscal_year0():2941 · _pct_val():2954 · get_analyst():2962 · get_dividends():3127 · _div_disk():3177 · _yh_chart_month():3208 · get_yield_px():3236 · get_risk_free():3265 · peer_group():3279 · is_cyclical_industry():3287 · peer_universe():3292 · peer_source():3318 · get_peers():3332 · usd_rate():3365 · _okv():3402 · _info_safe():3410 · _px_for():3431 · _snap_cap():3448 · _val_from_info():3460 · _val_fill():3505 · get_valuation():3590 · _val_alt():3629 · _val_empty():3681 · _val_disk():3686 · peer_refill():3709 · get_valuations():3738 · sec_ua():3788 · sec_status():3792 · _sec_down():3797 · _sec_get():3803 · sec_pack():3827 · sec_unpack():3834 · _sec_mirror():3842 · sec_mirror():3854 · _sec_cik_map():3863 · sec_cik():3878 · _sec_filings():3888 · _local():3905 · sec_parse_instance():3909 · sec_parse_labels():3949 · _humanize():3983 · _sec_label():3995 · _days():4006 · sec_revenue_breakdown():4013 · sec_kpis():4084 · _sec_folder():4148 · _sec_filing_data():4153 · get_revenue_breakdown():4180 · _rev_breakdown_direct():4199
- L4251 v3.8 — Çeyrek verileri: raporlanan çeyrekler + analistlerin çeyrek tahminleri (0q, +1q): get_quarterly():4254
- L4354 v3.9 — Analist görüşleri ve beklentiler · çeyrek finansallar (SEC companyfacts + Yahoo): get_analyst_detail():4357 · _sec_instant_series():4498 · _sec_periods():4549 · get_sec_quarterly():4563 · _sec_metric_series():4615 · _sec_facts_pack():4655 · get_av_quarterly():4720 · get_yf_quarterly_fin():4763 · _f_or_none():4817 · us_today():4822 · _nasdaq_earn_day():4826 · _finnhub_earn():4867 · earnings_week_start():4889 · get_earnings_week():4899 · _earn_scan():4918 · _yf_earn_dates():4930 · earnings_verdict():4952 · _earnings_info():4962 · get_earnings_info():5099 · uw_token():5139 · uw_status():5143 · _uw_get():5147 · get_uw_darkpool():5172 · text_sentiment():5266 · _mentions():5289 · _reddit_token():5306 · _reddit_posts():5323 · get_reddit_trending():5361 · _stocktwits():5385 · x_token():5414 · _gate_ok():5423 · _gate_fail():5428 · _gate_ok_reset():5435 · _gate_msg():5439 · _x_posts():5447 · finnhub_key():5482 · _finnhub_social():5486 · _score_posts():5538 · sentiment_label():5560 · hype_level():5566 · _social_sentiment():5581 · get_sentiment():5681 · sentiment_reset():5699 · news_text_score():5775 · news_type():5789 · _nitem():5801 · alphavantage_key():5813 · brave_key():5817 · _rss_news():5821 · _gated():5837 · _news_google():5855 · _news_yahoo():5861 · _news_sa():5866 · _news_nasdaq():5871 · _news_finnhub():5875 · _news_av():5896 · _brave_get():5930 · _brave_ts():5935 · _news_brave():5951 · _x_web():5967 · _sec_8k():5991 · get_wsb_top():6037 · get_stocktwits_trending():6056 · _news_scan():6075 · _news_pulse():6118 · get_news_pulse():6162 · _rate_score():6181 · hype_index():6186 · overall_sentiment():6259 · get_market_pulse():6274 · market_pulse_reset():6293 · _sec_ttm():6311 · _sec_annual():6351 · get_latest_basis():6365
- L6434 v5.13 — Long Term: Halbleiter-Kurse (PHLX SOX) und Short Interest (FINRA): get_semis_price():6479 · _finra_sym():6496 · finra_rows():6500 · _finra_si():6518 · get_share_profile():6548 · si_settlements():6597 · _mock_si():6612 · get_short_interest():6629 · si_schedule():6662
- L6675 v5.16 — Long Term: CBOE Volatility Index (VIX) · 1D / 5D / 1M / 6M / YTD / 1Y / 5Y / Max: _mock_vix_daily():6680 · _mock_vix_bars():6699 · get_vix():6718

## chart.py — 3.520 Zeilen · CHART_VERSION 5.65 · UI_VERSION 5.65
Chart-Komponente (pulse_chart), Browser-Sicherung (Vault), Long-Term-Grafiken
- L1 Anfang: norm_tf():61 · tf_name():68 · tf_short():72 · is_intraday():76 · interval_list():80 · _color():112 · merge_cfg():117 · _to_4h():172 · _resample():193 · _to_weekly():202 · _to_monthly():206 · norm_lb():236 · lb_days():240 · _intraday_period():250 · lookback_start():260 · visible_bars():276 · chart_data():290 · lookback_note():317 · _ser():337 · build_payload():350 · key_zones():445 · data_token():466 · frontend_version():481 · _component():493 · missing_frontend():502 · _ver_tuple():850 · _list_version():858 · list_versions():863 · _list_component():875 · list_available():903 · sortable_list():907 · _macro_html():1067 · _macro_version():1074 · macro_versions():1079 · _macro_component():1092
- L1124 v5.12 — Browser-Sicherung (localStorage): _vault_component():1166 · vault():1180
- L1195 v5.36 — Markets: mechanische 4-in-1 Weltzeituhr (London · Tokio · New York · Frankfurt): _clock_component():1815 · world_clock():1829
- L1847 v5.44 — Session & Liquidity Radar (Markets, rechte Spalte neben der ausgeklappten Uhr): _radar_component():1952 · session_radar():1966
- L1978 v5.13 — Long Term: Halbleiter-Chart (Kurs vs. Forward EPS) und Short-Interest-Chart (3 Tabs): _lt_fill():2692 · semis_html():2697 · si_html():2702 · _ms_lt():2708 · _lt_ser():2716 · vix_data():2721 · vix_html():2768 · econ_html():3366 · _nokbd_sel():3439 · macro_available():3446 · macro_map():3450 · render_chart():3460 · check_alerts():3484 · alert_text():3518

## macro.py — 1.053 Zeilen · MACRO_VERSION 5.65
Makro-Modul (pulse_macro)
- L1 Anfang: _parse_countries():277 · flag_emoji():302 · _now():315 · _num():319 · period_end():329 · period_label():357 · age_days():377 · _shift_months():387 · _get():404 · _code():423 · parse_sdmx():428 · _parse_sdmx_xml():455 · _pkey():488 · parse_imf():500 · fetch_imf():518 · parse_bis():546 · fetch_bis():578 · _oecd_pref():606 · parse_oecd():636 · _oecd_dims_from_structure():691 · _oecd_try():701 · fetch_oecd():709 · parse_wb():746 · fetch_wb():760 · merge():793 · build_payload():805 · _snap_path():852 · load_snapshot():856 · save_snapshot():865 · _count():877 · refresh():881 · _usable():928 · _set_snap():932 · _bg_refresh():938 · start_refresh():951 · get_macro():962 · is_loading():998 · reset_cache():1003 · fmt_pct():1011 · top():1015 · profile():1024 · bin_index():1040 · status_text():1047

## econ.py — 1.116 Zeilen · ECON_VERSION 5.65
Macro & Economic Data (Markets, unter der Global-Macro-Karte): FRED / OECD / IMF / ECB / Weltbank
- L1 Anfang: _s():91 · _rec():102 · _now():243 · _num():247 · _rnd():257 · _headers():261 · _get():266 · _post():277 · _note():294 · _get_retry():298 · set_keys():309 · _mdate():321 · _period_to_date():325 · _sdmx_rows():337 · _series():349 · _is_quarterly():355 · parse_oecd():367 · fetch_oecd():402 · parse_oecd_q():443 · parse_bls():482 · parse_dbnomics():507 · fetch_bls():527 · parse_bea():555 · fetch_bea():582 · parse_gh():604 · fetch_gh():626 · _wb_rows():646 · parse_wb_latest():654 · parse_wb_gold():669 · fetch_wb():692 · fetch_ecb():710 · _gidx():732 · _qidx():736 · transform():740 · encode():764 · _raw_of():776 · resolve():797 · _cinfo():825 · _g20():830 · xbars():834 · _qlab():874 · heat():878 · meta():903 · build_payload():908 · _snap_path():953 · load_snapshot():957 · save_snapshot():966 · _usable():978 · refresh():982 · _set_snap():1024 · _bg_refresh():1030 · start_refresh():1043 · _due():1053 · get_econ():1066 · is_loading():1108 · reset_cache():1113

## worker.py — 150 Zeilen · WORKER_VERSION 5.65
24/7-Worker für einen PC / VPS (Shared mode)
- L1 Anfang: _load_secrets():42 · configure():63 · status_line():88 · main():97

## broker.py — 251 Zeilen · BROKER_VERSION 5.65
Broker-Anbindung
- L1 Anfang: cfg():34 · enabled():53 · kill_switch():58 · ib_contract_spec():62 · _log():76 · _count_ok():86 · _ib():97 · _ib_place():116 · mirror():131 · read_summary():183 · _write_status():202 · _status_loop():216 · install():240

## ai_help.py — 471 Zeilen · AI_VERSION 5.65
Pulse AI (v5.59): Anbieter Gemini → Groq → OpenRouter mit Ausweichen, Sperrzeiten, Prompt, Glossar
- L42 yardımcılar: _key():43 · configured():51 · _cool():56 · _cooling():61 · status():66 · _err_text():76 · _retry_after():86 · _handle_fail():96 · _model_bad():111 · _mark_bad():115
- L120 model seçimi: _ver():121 · _gemini_models():126 · _groq_models():159 · _or_models():164
- L194 çağrılar: _call_gemini():195 · _call_openai():212 · _clean():230 · _try():237
- L276 kullanım sınırı: used_today():277 · _count():282
- L291 istem: system_prompt():300
- L320 sözlük: glossary():400
- L411 ana giriş: _norm_hist():412 · ask():427

## backtest_app.py — 934 Zeilen
Backtest Lab — eigene Streamlit-App (Oberfläche); Rechnen in btlab/
- L1 Anfang: _btlab_hot_reload():27
- L125 Speicher, Daten, Zugang: _secret():126 · get_store():136 · _store_for():143 · _pending_local():150 · local_copy_box():161 · _yahoo():182 · CachedYahoo [class]:186 · get_source():196 · _intraday():204 · CachedIntraday [class]:209 · get_intraday():232 · gate():239
- L253 Formatierung: fmt():254 · cls():266 · badge():276
- L282 Formular: _opt():283 · _decimals():290 · group_inputs():295 · form():320 · _load_rec_cached():468 · load_rec():473 · ledger_df():479
- L487 Ergebnisse: metrics_table():488 · equity_chart():515 · dd_chart():527 · regime_tables():541 · trade_log():591 · hold_tab():612 · _chart_payload():666 · chart_tab():670 · model_note():698 · show_result():732 · run_now():827 · intro():844 · history_view():863 · run_picker():881 · main():908

## btlab/config.py — 746 Zeilen
Backtest Lab: Einstellungen, Optionen, Ein-Änderung-Regel (diff)
- L1 Anfang: _c():52 · _n():57 · _i():62
- L66 strateji parametreleri (engine sınırlarıyla aynı)
- L267 filtreler
- L334 çıkışlar: strat_label():467 · spec_of():471 · field():475 · is_crypto():485 · visible():493 · _cast():512 · _num():528 · norm_group():536 · _compat():556 · default_cfg():588 · normalize():598 · clean_tickers():622 · flatten():631 · diff():644 · primary():655 · describe():675 · nice_key():683 · fmt_num():689 · nice_val():696 · cfg_hash():714 · _active():719 · summary():732

## btlab/universe.py — 221 Zeilen
Backtest Lab: Universen (S&P 500 / Nasdaq-100 historisch, Russell 2000, Krypto, eigene Liste)
- L1 Anfang: yahoo_sym():39 · _get():43 · _flat_cols():50 · parse_constituents():56 · parse_changes():63 · reconstruct():82 · is_member():97 · parse_iwm():107 · offline_lists():121 · _cached():141 · resolve():150 · _done():216

## btlab/data.py — 298 Zeilen
Backtest Lab: Kursdaten (Yahoo / Pickle), Fingerabdruck
- L1 Anfang: clean():16 · PickleSource [class]:37 · YahooSource [class]:69
- L108 v1.6: gün içi mumlar (kripto): clean_intraday():117 · IntradaySource [class]:137 · PickleIntraday [class]:255 · fingerprint():277 · calendar():286 · realized_vol():295

## btlab/strategies.py — 590 Zeilen
Backtest Lab: Signale 1:1 aus engine.py (Gen.at), Pattern breakout (AIGen)
- L1 Anfang: timeframe():27 · variants():38 · strat_params():47 · make():87 · _Base [class]:96 · Gen [class]:148 · _disk_path():411 · disk_get():420 · disk_put():436 · AIGen [class]:451 · ichimoku_tv():542 · tv_tag():557 · asof_true():561 · plan():569

## btlab/paper.py — 364 Zeilen
Backtest Lab v1.8: Studien-Strategien (VIX ETN, ORB-Retest, VP-MACD, KAMA) — PaperGen
- L1 Anfang: vix_symbols():38 · vix_ctx():42 · params():51 · _ema():64 · PaperGen [class]:68

## btlab/exits.py — 446 Zeilen
Backtest Lab: Ausstiegsmotor (Strategie-Standard + Stop / Ziel / Trailing / Zeit)
- L1 Anfang: _ok():29 · simulate():33 · _cloud_shown():314 · _cloud_stop_name():337 · _g():367 · _trail_name():374 · why_text():400

## btlab/filters.py — 220 Zeilen
Backtest Lab: Marktregime (nur Vergangenheitsdaten) und Einstiegsfilter
- L1 Anfang: hysteresis():18 · Market [class]:35 · allow():134 · vol_scale():194 · regime_size():203

## btlab/sim.py — 710 Zeilen
Backtest Lab: ein Lauf (Universum → Daten → Signale → Filter → Ausstieg → Kennzahlen → Regime)
- L1 Anfang: _gen_key():35 · _make_one():41 · _prewarm():50 · _gen():118 · warm_bars():137 · mday():146 · _sig_daily():151 · _noop():157 · run():161 · _intra_warn():427 · _realized_vol():444 · _sizing_run():450 · _side_kpis():458 · _mark_taken():470 · _vol_at():476 · _rank_inputs():483 · _rank_cv():489 · _when():501 · _trade():505 · trades_frame():629 · _checks():636 · _warnings():665 · _seal():677 · verdict():689

## btlab/metrics.py — 435 Zeilen
Backtest Lab: Kennzahlen, Portfoliomodell, Deflated Sharpe
- L1 Anfang: norm_cdf():27 · norm_ppf():31 · _live():59 · _gross():66 · daily_book():78 · _unit_path():128 · _num():156 · rank_day():164 · risk_returns():189 · _ret_path():253 · vol_returns():282 · side_returns():344 · returns():363 · kpis():368 · exposure():402 · deflated_sharpe():421

## btlab/regime.py — 232 Zeilen
Backtest Lab: Regime-Analyse, Ex-post-Bärenphasen, Vorschläge (je eine Änderung)
- L1 Anfang: expost_phases():20 · detection_lag():51 · _pf():65 · matrix():70 · gap_stats():94 · _row():111 · suggestions():118 · bull_bear_table():221

## btlab/checks.py — 171 Zeilen
Backtest Lab: Lookahead-Test (abgeschnittene Daten), Ausführung, Daten, Stichprobe
- L1 Anfang: _same():19 · lookahead_signals():32 · _brief():62 · lookahead_market():69 · execution():99 · data_quality():140 · sample_size():155 · market_builder():162

## btlab/chartdata.py — 516 Zeilen
Backtest Lab: Trade-Chart-Daten (Indikatoren, Filterstreifen, Trades, Stop-Verlauf) → assets/
- L1 Anfang: _fin():31 · _r():38 · _s():42 · _Win [class]:47 · _labels():77 · _stock_state():84 · _decimals():95 · _indicators():100 · _shapes():249 · _bar_ts():283 · build():290 · chart_height():498 · html():503 · frame_height():513

## btlab/store.py — 396 Zeilen
Backtest Lab: Speicher (lokal / GitHub btlab/), ledger.csv, LAB_NOTES.md
- L1 Anfang: _jsonable():30 · ledger_row():47 · _csv():68 · _dev_only():72 · hold_bytes():79 · hold_load():89 · _Base [class]:97 · LocalStore [class]:189 · GitHubStore [class]:217 · pending_runs():288 · copy_runs():295 · _f():329 · _num():341 · hold_txt():349 · _effect():358 · notes():368

## btlab/cli.py — 146 Zeilen
Backtest Lab: Kommandozeile für Claude
- L1 Anfang: _store():24 · _set():38 · main():53

