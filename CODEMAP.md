# Pulse — Code-Karte (automatisch erzeugt)

Erzeugt mit `python tools/codemap.py`. Zeilennummern gelten genau für diesen Stand — nach jeder Änderung neu erzeugen.

So benutzen: Erst hier die Stelle suchen, dann gezielt lesen (`grep -n`, `sed -n 'A,Bp'`). Ganze Dateien nicht komplett lesen.

## app.py — 12.907 Zeilen · APP_VERSION 5.30
Streamlit-Oberfläche: Seiten, Panels, Bots, Login, Profil, Browser-Sicherung
Seiten (main): Markets → render_piyasalar · Valuation → render_value · Long Term → render_longterm · Short Term → render_short · Demo → render_demo · Backtest → render_backtest · Forex & News → render_forex
- L1 Anfang: _mod_versions():77 · _reload_lock():84 · _stale_opt():89
- L130 Ayarlar (Streamlit Secrets / ortam değişkenleri) → backend + veri katmanı: _sec():132 · _boot_config():145 · _monitor_boot():179
- L187 Tasarım sabitleri
- L235 Streamlit sürüm uyumluluğu (use_container_width → width="stretch"): _wkw():240 · _light_fig():252 · plot():266 · picked_x():278 · table():293 · button():297 · toggle():301 · lmap():328 · H():333
- L342 Kalıcı durum (link tıklamalarında kaybolmasın) + query param: _store():348 · _qp():401 · _pl_v514():425 · _profile_of_session():443 · _profile_load():474 · _save_state():514 · link():609 · _consume():615 · anchor():636 · reorder_merge():643 · apply_move():655 · move_item():676
- L738 Biçim yardımcıları: safe_url():740 · esc():745 · tr():750 · pct():760 · chg():770 · ext_html():781 · ext_text():787 · ext_row():792 · px_when():797 · pdec():811 · money():821 · big():829 · col():842 · _av_ini():849 · avatar():854 · svg_spark():878 · src_chip():893 · badge():901 · seg():905 · step_head():930
- L936 Stil
- L1949 Grafikler: _layout():1951 · _rangebreaks():1961 · handle_chart_event():1991 · apply_pending_tf():2019 · render_big_chart():2028 · candle_label():2057 · price_chart():2065 · compute_tech():2098 · gauge():2124 · pivots():2139
- L2148 Üst bar + arama: render_search():2176 · theme_vars():2304 · theme_css():2318 · panel():2336 · notes_body():2342 · _notify_save():2374 · notify_settings():2389 · notify_pull():2479 · _pulse_live_impl():2516 · account_body():2529 · render_sidebar():2580 · render_header():2607 · health_panel():2633
- L2650 BÖLÜM: PİYASALAR: range_controls():2652 · period_stats():2667
- L2682 v4.0 — Bilanço (earnings): şirket özetindeki kart + haftalık takvim: _eday():2688 · _est_snapshot():2695 · earnings_card():2703 · _ecal_item():2806 · _ecal_slot():2837 · render_earnings_week():2849 · _next_earn_txt():2916 · render_chart_panel():2930 · grade_color():3017 · _grade_cached():3031 · _toggle_ind():3035 · render_tech():3040 · render_sr():3132 · news_link():3165 · news_rows():3174
- L3197 v4.8 — izleme listelerinde özel sıralama (sürükle-bırak + ↑ / ↓), kalıcı: av_parts():3199 · list_event():3215 · _wl_set():3226 · watch_list_ui():3235 · _wl_resolve():3272 · _wl_pick():3295 · _wl_label():3311 · render_watchlist_compact():3316 · squarify():3366 · html_treemap():3409 · heat_color():3431 · render_sector_block():3436 · render_sector_map():3454 · _mv_cap_txt():3488 · render_movers():3494 · _macro_fallback():3572 · _macro_section():3590 · _econ_section():3632 · _econ_mp():3655 · _econ_render():3662 · _econ_poll_impl():3679 · render_piyasalar():3703
- L3767 BÖLÜM: DEĞER ANALİZİ: _fill_self_vals():3769 · value_bundle():3819 · vp_state():3927 · vp_kwargs():4008 · build_path():4038 · _vg_changed():4051 · _vg_reset():4067 · render_basis():4077 · value_cfg():4109 · _model_kwargs():4216 · fin_bar_chart():4220 · rgba():4238 · _clean():4246 · bar_fig():4250 · line_fig():4281 · eps_proj_fig():4301 · peer_scatter():4331 · fair_path_chart():4372 · quarter_bar_fig():4454 · _src_badge():4480 · render_quarters():4492 · _cell():4597 · _nm():4617 · _vmark():4622 · render_value():4633 · render_value_head():4670 · _qv():4739
- L4751 v4.1 çeyrek sonuçları (çok yıllı grafik): quarter_rows():4762 · quarters_fig():4768 · _fy_tag():4822 · render_fund_quarters():4827 · _quarter_table():4886 · render_analyst_panel():4944 · _an_rating():4971 · _an_gauge():4979 · _an_chip():5003 · _an_cards():5010
- L5140 v4.2 Fundamentals: çeyrek detayı (drill-down): _fd_key():5171 · _fd_close():5175 · _fd_year_cb():5185 · _fd_cat_cb():5195 · _fd_chg():5201 · fd_fig():5213 · render_fund_drill():5260 · render_value_fundamentals():5410 · _sc_chg():5475 · _fund_rest():5481 · fmt_count():5526 · _fy_label():5539 · render_revenue_mix():5546
- L5640 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) · Short Interest (FINRA): _lt_colors():5645 · _ms():5658 · _rnd():5666 · render_lt_semis():5674 · _si_options():5703 · _si_label():5713 · _si_fmt_sh():5718 · si_data():5726 · render_lt_short():5754 · render_lt_vix():5817 · _quote_box():5831 · render_lt_quote():5839 · render_longterm():5849
- L5904 BÖLÜM: SHORT TERM (Swing & Kısa Vade): run_scan():5907 · get_regime():5920 · _flt_reset():5931 · cond_editor():5940 · render_filter_editor():5965
- L5996 kayıtlı filtreler: flt_snapshot():5997 · apply_pending_filter():6004 · render_saved_filters():6024 · _seed_journal():6085 · opp_chart():6098
- L6118 YAPAY ZEKA TRADE FIRSATLARI: _pl():6138 · _plf():6142 · st_overlay():6147 · _bar_date():6229 · render_flow_box():6236 · _sbar():6313 · render_market_pulse():6319 · render_sentiment_box():6392 · _pulse_section():6502 · strat_legend():6512 · render_st_focus():6534 · state_style():6612 · ai_token():6629 · run_ai_scan():6636 · run_strat_scan():6709 · run_ichi_scan():6741 · ai_chart():6777 · push_notes():6804 · strat_steps_html():6845 · conf_checks_html():6856 · render_ai_opps():6881 · _live_pc():7075 · _side_chip():7083 · _side_cell():7094 · render_ai_detail():7099
- L7192 v4.3 — Demo hesabı (kâğıt işlem) + otomatik işlem botları: _me():7203 · toast_later():7208 · flush_toasts():7213 · orders_check():7218 · _demo_sig():7234 · _orders_live_impl():7243 · demo_state():7270 · demo_resolve():7280 · demo_order():7300 · demo_limit():7353 · _log_col():7365 · _demo_actions():7371 · alloc_html():7437 · bot_profit_fig():7454 · _bot_when():7478 · _bots_body():7485 · render_bots_section():7630 · render_demo():7642 · px_step():7652 · result_line():7666 · sltp_inputs():7677 · _next_tp():7737 · orders_editor():7743 · _acct_opt():7789 · _demo_acc_cb():7793 · render_demo_accounts():7800 · _demo_create_form():7828 · _demo_manage():7855 · rc_resolve():7928 · rc_options():7947 · _san():7956 · _is_frac():7960 · risk_size():7965 · render_risk_calc():7988 · breach_html():8105 · _guard_keys():8121 · _guard_cb():8126 · pl_b():8139 · render_risk_panel():8152 · render_pending():8241 · _render_demo_body():8317
- L8651 v5.8 — ÇOKLU İNDİKATÖR UYUMSUZLUĞU · PAIR LAB · MOMENTUM ROTASYONU: div_params():8657 · div_settings_ui():8668 · div_guide_html():8723 · div_breakdown_html():8740 · _yf_period():8775
- L8781 Pair Lab: pl_cfg():8788 · pl_pairs():8795 · run_pair_lab():8808 · run_pair_detail():8835 · _pl_token():8847 · _pl_run_cb():8851 · _pl_to_bot_cb():8858 · _pl_kpi_row():8865 · render_pair_lab():8886 · render_pair_detail():9034
- L9112 Momentum rotation: ro_cfg():9117 · ro_universe():9126 · run_rotation():9133 · _ro_to_bot_cb():9150 · render_rotation():9155 · _worker_chip():9299 · _bot_uni_txt():9311 · _bot_size_txt():9318 · _bot_extra_html():9326 · _bot_auto_name():9384 · _bot_size_box():9395 · _flt_card():9403 · render_bot_form():9418 · _bot_form_special():9518 · _bot_add():9588 · render_short():9599 · render_own_filter():9621 · render_journal():9819
- L9874 BÖLÜM: BACKTEST (Strateji Laboratuvarı): bt_symbol():9879 · _bt_quick_pick():9888 · _data_token():9894 · bt_cfg():9902 · _bt_xmin():9920 · _bt_reset():9926 · _bt_load():9936 · run_backtest():9969 · _bt_custom_rules():9990 · _bt_strategy_rules():10064 · _bt_strat_cb():10176 · _ichi_preset_cb():10183 · _bt_settings():10198 · _kpi():10257 · _bt_results():10262 · render_backtest():10506
- L10544 BÖLÜM: FOREX & HABERLER: _cal_sync():10549 · _cal_set():10553 · cal_currency_picker():10559 · render_calendar():10585 · render_forex():10660
- L10794 AKIŞ
- L10797 GİRİŞ EKRANI (Pulse — App Entry tasarımı) · şimdilik her e-posta / şifre kabul edilir: _ecss():10813 · _entry_bg():10872 · _pw_norm():10895 · _pw_hash():10899 · _pw_check_raw():10905 · _pw_check():10916 · _same():10930 · _norm_email():10934 · _rec():10938 · _users_of():10944 · auth_store():10956 · auth_load():10987 · auth_user():10996 · _auth_write():11002 · auth_upsert():11022 · auth_remove():11044 · auth_save():11051 · owner_key():11056 · _temp_password():11064 · secrets_snippet():11068 · _auth_guard():11080 · _auth_locked():11085 · _auth_fail():11096 · _client_tag():11100 · auth_valid():11110 · is_owner():11131 · _sign_in():11135 · _auth_header():11193 · _auth_msg():11200 · _set_mode():11206 · _btn_link():11213 · _mask_email():11217 · _send_code():11222 · _where_hint():11243 · render_auth():11254 · _render_reset():11389 · _mail_temp_pw():11519 · users_admin():11533 · setup_status():11585 · imprint_html():11637 · render_footer():11675
- L11713 v5.12 — Dauerhaft speichern: Server (+ GitHub-Datenspeicher) und Browser-Sicherung: _vault_ns():11718 · _vault_when():11722 · _vault_sum_txt():11730 · _vault_check():11736 · browser_vault():11771 · render_vault_prompt():11812 · storage_line_html():11847 · main():11914 · _mon():11952 · vtype_choice():11959 · checks_html():11978 · cycle_fig():11990 · yield_fig():12020 · debt_fig():12039 · timing_html():12057 · fair_value_html():12096 · render_value_model():12141 · render_model_drivers():12245 · render_value_future():12325 · parse_peers():12594 · render_peer_editor():12603 · render_value_peers():12642 · render_value_cycle():12760 · render_value_quality():12854

## backend.py — 3.314 Zeilen · BACKEND_VERSION 5.30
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

## engine.py — 10.074 Zeilen · ENGINE_VERSION 5.30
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
- L3931 2) defansif: dividend_stats():3932 · ddm_two_stage():3983 · _trend():3996 · _row_check():4005 · defensive_models():4009 · _bn():4102
- L4112 3) büyüme teknolojisi: target_margin_dcf():4113 · reverse_target_dcf():4135 · ev_sales_regression():4156 · growth_models():4182 · recurring_checks():4241
- L4260 4) sermaye yoğun & donanım: roic_series():4261 · eva_value():4269 · hist_ev_ebitda():4289 · capital_models():4298 · cyclical_checks():4401
- L4429 v3.7 — yarım mum hacmi · fiyat boşlukları (gap) · grafik indikatörlerinin değerlendirmesi: bar_progress():4431 · vol_ratio():4476 · price_gaps():4487 · tf_kind():4528 · _ib_row():4537 · _slope_word():4541 · _ma_row():4549 · _rsi_row():4567 · _macd_row():4584 · _stoch_row():4602 · _boll_row():4618 · _dir_row():4643 · _adx_row():4658 · _vol_row():4671 · _atr_row():4687 · _wt_row():4699 · _nw_row():4715 · _zones_row():4731 · _div_row():4758 · _vwap_row():4773 · indicator_board():4800
- L4900 v3.8 — Çeyrek çeyrek patika: raporlanan / analist / model (yıllık tahminden dağıtılan): _q_ends():4905 · _spread():4910 · quarter_path():4932
- L5068 v3.9 — Mali yıl → çeyrek finansallar (SEC dönemlerinden ya da Yahoo çeyreklerinden): _ts():5074 · fiscal_quarters():5083 · _med_d():5240 · hist_rev_drop():5245 · hist_cagr():5256 · driver_hist():5264 · driver_trough():5356 · driver_margin_defaults():5364 · driver_defaults():5376 · driver_path():5402 · driver_sensitivity():5597 · setup_geometry():5623 · order_blocks():5699 · volume_spikes():5788 · bot_cfg():5863 · bot_signal_ai():5884 · bot_signal_filter():5928 · bot_slot():5950 · pair_slot():5958 · bot_size():5965 · bot_manage():5986 · ichi_bot_params():6139 · ichi_market_params():6144 · ichi_market_name():6153 · strat_params():6165 · strat_info():6202
- L6361 Doppelter Donchian: donchian_series():6362 · donchian_sim():6388 · _vx_at():6411 · strat_donchian():6423
- L6477 Flagge nach starkem Anstieg: _flag_at():6478 · strat_flag():6516
- L6569 Ichimoku (v5.1): ichimoku_series():6570 · ichi_kumo_ages():6587 · ichi_fresh_trigger():6603 · ichi_grade():6618 · ichi_age_text():6630 · _ichi_ok():6642 · _ichi_trend_ok():6652 · _ichi_bounce():6664 · _ichi_weekly_masks():6677 · _ichi_rule_masks():6700 · _ichi_rule_note():6716 · _ichi_classic():6730 · _ichi_staged_flags():6796 · _ichi_staged():6809 · strat_ichimoku():6891 · ichi_status():6919 · kijun_stop():6954 · cloud_stop():6970
- L6994 WaveTrend + Nadaraya-Watson (v5.1): nw_causal():6995 · wavetrend_series():7015 · _wt_cross_up():7026 · _wt_touch():7031 · _wt_sig_at():7035 · strat_wavetrend():7050
- L7094 plan, teyitler, skor: strat_plan():7095 · _weekly():7201 · _ck():7219 · check_15m():7228 · checks_score():7239 · strat_checks():7250 · _strat_score():7524 · strat_evaluate():7528 · strat_apply_15m():7558 · strat_summary():7570 · strat_fresh():7596 · bot_signal_strat():7608 · channel_stop():7680
- L7694 grafikte çizim: _steps():7695 · strategy_geometry():7705
- L7941 backtest: describe_strategy():7947 · _bt_ichi_staged():7994 · backtest_strategy():8119 · cmf():8364 · momentum():8373 · vw_macd():8378 · div_inds():8440 · div_ind_text():8446 · div_series():8457 · div_context():8491 · _div_at():8510 · div_scan():8579 · div_signal_at():8593 · div_pack():8613 · div_targets():8635 · _div_hit_rows():8649 · strat_divergence():8662 · div_many():8749 · div_ind_stats():8778 · pair_key():8898 · pair_parse():8902 · pair_cfg():8916 · eg_pvalue():8934 · _ols():8947 · adf_t():8957 · half_life():8977 · eg_test():8992 · _pair_idx():9006 · pair_frame():9015 · pair_zscore():9027 · pair_backtest():9057 · pair_verdict():9157 · pair_analyze():9188 · pair_rank_key():9222 · pair_signal_live():9231 · rot_cfg():9293 · rot_universe():9309 · rot_frame():9322 · rot_scores():9341 · rot_pick():9377 · _month_last():9394 · _rot_risk_on():9402 · rot_backtest():9412 · rot_rank():9503 · _first_ok():9550 · _clamp():9558 · _bitem():9562 · core_inputs():9567 · _mult():9640 · core_models():9655 · _in_band():9703 · merge_methods():9707 · value_label():9729
- L9741 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) und Short Interest: semis_ref():9784 · yoy_weekly():9795 · _nearest():9818 · si_frame():9829 · si_kpis():9886 · _ts_naive():9922 · _split_factor():9927 · si_split_adjust():9936 · _anchor_curve():9979 · si_fill():9991

## mock_data.py — 6.234 Zeilen · DATA_VERSION 5.30
Daten: Yahoo / SEC / FINRA mit Cache, Testdaten ohne Internet
- L59 Önbellek: _degraded():61 · _ttl_cache():76 · _pmap():101 · _num():110 · _g():118
- L127 Sembol evreni: _build_names():292 · company_name():316 · company_sector():320 · logo_url():324 · logo_state():339 · _logo_probe():347 · logo_check():366 · _logo_pool():382 · _seed():390
- L395 Sentetik (mock) fiyat — yalnızca bilinen semboller, veri gelmezse: _syn_vol():407 · _synth():419
- L442 Düşük seviye çekiciler: _clean_ohlc():444 · _split_batch():464 · _download():491 · _batch_short():505 · _batch_long():510 · _split_map():514 · get_history_max():525 · get_history():541 · get_ohlc():560 · _synth_intraday():572 · get_intraday():603 · add_emas():622
- L631 Fiyat özetleri (toplu): _ts_in():643 · us_hours():653 · _prev_session():671 · _et_min_de():681 · ext_window():688 · live_window():706 · live_merge():722 · us_regular_open():749 · ext_eligible():756 · market_phase():765 · _ext_phase_of():784 · _batch_ext():804 · _batch_ext5():811 · _ext_pick():817 · get_ext_quotes():889 · _ext_raw():923 · get_ext():941 · live_detail():962 · get_quotes():971 · _batch_live():1004 · get_live_quotes():1008 · get_quote():1034 · _mock_index_item():1045 · get_index_summary():1054
- L1073 Şirket / sembol detayı: _fi_get():1075 · _ts():1091 · _type_desc():1104 · _real_detail():1111 · _mock_detail():1185 · get_company_detail():1218
- L1231 Haberler (gerçek: yfinance) + başlık duyarlılığı: _sentiment():1240 · _age():1245 · _thumb_url():1256 · _parse_news_item():1267 · get_company_news():1302 · get_watchlist_news():1318 · _search_news():1332 · _top_score():1367 · _top_pick():1375 · get_forex_news():1395
- L1442 Ekonomik takvim (ForexFactory haftalık JSON → TradingEconomics → mock): tr_date_label():1464 · _calendar_all():1469 · _cal_tokens():1546 · cal_num():1553 · cal_eval():1566 · _tv_fmt():1580 · _tv_calendar():1595 · _attach_actuals():1630 · get_calendar_rows():1669
- L1718 Makro şerit, pariteler: _series_or_synth():1720 · get_macro_strip():1728 · fx_all():1750 · fx_pairs():1754 · fx_pair_for_symbol():1758 · fx_symbol():1763 · fx_meta():1767 · get_fx_list():1774 · get_fx_history():1786
- L1794 Sektörler: günlük performans, aylık performans, şirket ısı haritası: sector_by_etf():1796 · get_sector_performance():1800 · get_sector_month_perf():1807 · get_sector_constituents():1822
- L1837 Swing tarayıcı evreni + bilanço takvimi: get_universe_history():1840 · get_earnings_map():1859 · earnings_days():1879
- L1891 Top movers / losers (Yahoo tarayıcıları): _screen_quotes():1893 · _fallback_movers():1906 · get_top_movers():1913 · get_top_losers():1925 · _mv_queries():1952 · _mv_screen():1975 · _mv_trending():1995 · mv_region():2011 · _mv_row():2021 · _mv_fill_ext():2050 · _mv_mock_pool():2101 · get_mover_pool():2119 · mv_default_session():2149 · mv_live():2156 · rank_movers():2175 · get_movers():2206
- L2218 v5.3 — Bilanço takvimine her zaman eklenen büyük şirketler: earn_focus():2225
- L2232 Yaklaşan IPO'lar: _mock_ipos():2234 · get_upcoming_ipos():2248
- L2294 Fear & Greed (CNN): _fg_label():2296 · get_fear_greed():2310
- L2332 Ucuz şirketler (PEG / Forward PE) — Yahoo "undervalued_large_caps": get_value_stocks():2335
- L2376 Sembol arama (yerel + Yahoo Search): _local_type():2382 · search_symbols():2397
- L2427 Teşhis: get_data_health():2430 · _num_money():2459 · _nasdaq_screener():2475 · _snapshot_fallback():2490 · get_market_snapshot():2510 · get_daily_batch():2542 · get_intraday_batch():2563 · _rss_fetch():2592 · _rss_to_items():2624 · _yahoo_rss():2653 · _google_rss():2662 · _dedupe_news():2670
- L2681 v3.3 — Finansal tablolar, analist tahminleri ve rakip listesi: _clean_stmt():2683 · get_statements():2699 · _fiscal_year0():2718 · _pct_val():2731 · get_analyst():2739 · get_dividends():2904 · get_risk_free():2917 · peer_group():2931 · is_cyclical_industry():2939 · peer_universe():2944 · peer_source():2970 · get_peers():2984 · usd_rate():3017 · _okv():3054 · _info_safe():3062 · _px_for():3083 · _snap_cap():3100 · _val_from_info():3112 · _val_fill():3154 · get_valuation():3234 · _val_alt():3271 · get_valuations():3312 · sec_ua():3362 · sec_status():3366 · _sec_down():3371 · _sec_get():3377 · sec_pack():3401 · sec_unpack():3408 · _sec_mirror():3416 · sec_mirror():3428 · _sec_cik_map():3437 · sec_cik():3452 · _sec_filings():3462 · _local():3479 · sec_parse_instance():3483 · sec_parse_labels():3523 · _humanize():3557 · _sec_label():3569 · _days():3580 · sec_revenue_breakdown():3587 · sec_kpis():3658 · _sec_folder():3722 · _sec_filing_data():3727 · get_revenue_breakdown():3754 · _rev_breakdown_direct():3773
- L3825 v3.8 — Çeyrek verileri: raporlanan çeyrekler + analistlerin çeyrek tahminleri (0q, +1q): get_quarterly():3828
- L3928 v3.9 — Analist görüşleri ve beklentiler · çeyrek finansallar (SEC companyfacts + Yahoo): get_analyst_detail():3931 · _sec_instant_series():4068 · _sec_periods():4116 · get_sec_quarterly():4130 · _sec_facts_pack():4161 · get_av_quarterly():4229 · get_yf_quarterly_fin():4272 · _f_or_none():4326 · us_today():4331 · _nasdaq_earn_day():4335 · _finnhub_earn():4376 · earnings_week_start():4398 · get_earnings_week():4408 · _earn_scan():4427 · _yf_earn_dates():4439 · earnings_verdict():4461 · _earnings_info():4471 · get_earnings_info():4608 · uw_token():4648 · uw_status():4652 · _uw_get():4656 · get_uw_darkpool():4681 · text_sentiment():4775 · _mentions():4798 · _reddit_token():4815 · _reddit_posts():4832 · get_reddit_trending():4870 · _stocktwits():4894 · x_token():4923 · _gate_ok():4932 · _gate_fail():4937 · _gate_ok_reset():4944 · _gate_msg():4948 · _x_posts():4956 · finnhub_key():4991 · _finnhub_social():4995 · _score_posts():5047 · sentiment_label():5069 · hype_level():5075 · _social_sentiment():5090 · get_sentiment():5190 · sentiment_reset():5208 · news_text_score():5284 · news_type():5298 · _nitem():5310 · alphavantage_key():5322 · brave_key():5326 · _rss_news():5330 · _gated():5346 · _news_google():5364 · _news_yahoo():5370 · _news_sa():5375 · _news_nasdaq():5380 · _news_finnhub():5384 · _news_av():5405 · _brave_get():5439 · _brave_ts():5444 · _news_brave():5460 · _x_web():5476 · _sec_8k():5500 · get_wsb_top():5546 · get_stocktwits_trending():5565 · _news_scan():5584 · _news_pulse():5627 · get_news_pulse():5671 · _rate_score():5690 · hype_index():5695 · overall_sentiment():5768 · get_market_pulse():5783 · market_pulse_reset():5802 · _sec_ttm():5820 · _sec_annual():5860 · get_latest_basis():5874
- L5938 v5.13 — Long Term: Halbleiter-Kurse (PHLX SOX) und Short Interest (FINRA): get_semis_price():5983 · _finra_sym():6000 · finra_rows():6004 · _finra_si():6022 · get_share_profile():6052 · si_settlements():6101 · _mock_si():6116 · get_short_interest():6133 · si_schedule():6166
- L6179 v5.16 — Long Term: CBOE Volatility Index (VIX) · 1D / 5D / 1M / 6M / YTD / 1Y / 5Y / Max: _mock_vix_daily():6184 · _mock_vix_bars():6203 · get_vix():6222

## chart.py — 2.735 Zeilen · CHART_VERSION 5.30 · UI_VERSION 5.30
Chart-Komponente (pulse_chart), Browser-Sicherung (Vault), Long-Term-Grafiken
- L1 Anfang: norm_tf():61 · tf_name():68 · tf_short():72 · is_intraday():76 · interval_list():80 · _color():112 · merge_cfg():117 · _to_4h():172 · _resample():193 · _to_weekly():202 · _to_monthly():206 · norm_lb():236 · lb_days():240 · _intraday_period():250 · lookback_start():260 · visible_bars():276 · chart_data():290 · lookback_note():317 · _ser():337 · build_payload():350 · key_zones():445 · data_token():466 · frontend_version():481 · _component():493 · missing_frontend():502 · _ver_tuple():850 · _list_version():858 · list_versions():863 · _list_component():875 · list_available():903 · sortable_list():907 · _macro_html():1067 · _macro_version():1074 · macro_versions():1079 · _macro_component():1092
- L1124 v5.12 — Browser-Sicherung (localStorage): _vault_component():1166 · vault():1180
- L1195 v5.13 — Long Term: Halbleiter-Chart (Kurs vs. Forward EPS) und Short-Interest-Chart (3 Tabs): _lt_fill():1909 · semis_html():1914 · si_html():1919 · _ms_lt():1925 · _lt_ser():1933 · vix_data():1938 · vix_html():1985 · econ_html():2581 · _nokbd_sel():2654 · macro_available():2661 · macro_map():2665 · render_chart():2675 · check_alerts():2699 · alert_text():2733

## macro.py — 1.053 Zeilen · MACRO_VERSION 5.30
Makro-Modul (pulse_macro)
- L1 Anfang: _parse_countries():277 · flag_emoji():302 · _now():315 · _num():319 · period_end():329 · period_label():357 · age_days():377 · _shift_months():387 · _get():404 · _code():423 · parse_sdmx():428 · _parse_sdmx_xml():455 · _pkey():488 · parse_imf():500 · fetch_imf():518 · parse_bis():546 · fetch_bis():578 · _oecd_pref():606 · parse_oecd():636 · _oecd_dims_from_structure():691 · _oecd_try():701 · fetch_oecd():709 · parse_wb():746 · fetch_wb():760 · merge():793 · build_payload():805 · _snap_path():852 · load_snapshot():856 · save_snapshot():865 · _count():877 · refresh():881 · _usable():928 · _set_snap():932 · _bg_refresh():938 · start_refresh():951 · get_macro():962 · is_loading():998 · reset_cache():1003 · fmt_pct():1011 · top():1015 · profile():1024 · bin_index():1040 · status_text():1047

## econ.py — 1.116 Zeilen · ECON_VERSION 5.30
Macro & Economic Data (Markets, unter der Global-Macro-Karte): FRED / OECD / IMF / ECB / Weltbank
- L1 Anfang: _s():91 · _rec():102 · _now():243 · _num():247 · _rnd():257 · _headers():261 · _get():266 · _post():277 · _note():294 · _get_retry():298 · set_keys():309 · _mdate():321 · _period_to_date():325 · _sdmx_rows():337 · _series():349 · _is_quarterly():355 · parse_oecd():367 · fetch_oecd():402 · parse_oecd_q():443 · parse_bls():482 · parse_dbnomics():507 · fetch_bls():527 · parse_bea():555 · fetch_bea():582 · parse_gh():604 · fetch_gh():626 · _wb_rows():646 · parse_wb_latest():654 · parse_wb_gold():669 · fetch_wb():692 · fetch_ecb():710 · _gidx():732 · _qidx():736 · transform():740 · encode():764 · _raw_of():776 · resolve():797 · _cinfo():825 · _g20():830 · xbars():834 · _qlab():874 · heat():878 · meta():903 · build_payload():908 · _snap_path():953 · load_snapshot():957 · save_snapshot():966 · _usable():978 · refresh():982 · _set_snap():1024 · _bg_refresh():1030 · start_refresh():1043 · _due():1053 · get_econ():1066 · is_loading():1108 · reset_cache():1113

## worker.py — 150 Zeilen · WORKER_VERSION 5.30
24/7-Worker für einen PC / VPS (Shared mode)
- L1 Anfang: _load_secrets():42 · configure():63 · status_line():88 · main():97

## broker.py — 184 Zeilen · BROKER_VERSION 5.30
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

