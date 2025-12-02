# 航班管理系统（Airline Reservation System）

本项目基于 Python、PostgreSQL 和 CustomTkinter 实现一个桌面端航班管理系统，支持用户登录、航班管理、乘客管理、机票管理、航线管理和订单管理等功能。系统结构清晰、界面简洁，可作为课程设计或桌面信息管理系统示例。

## 功能概览

### 用户系统
- 注册、登录  
- 使用 bcrypt 进行密码加密  

### 航班管理
- 航班新增、编辑、删除  
- 表格展示与滚动浏览  

### 乘客管理
- 乘客信息增删改  
- 支持搜索  

### 机票管理
- 创建和删除机票  
- 与航班、乘客实时关联  

### 航线管理
- 管理起点、终点、距离等字段  

### 订单管理
- 增删查询订单  
- 支持航班 + 乘客组合查询  

## 技术栈
- Python  
- CustomTkinter / Tkinter  
- PostgreSQL  
- psycopg2  
- bcrypt  

## 项目结构
```
Airline-System/
├── src/
│ ├── auth/ # 登录/注册模块
│ ├── flights/ # 航班管理
│ ├── tickets/ # 机票管理
│ ├── passengers/ # 乘客管理
│ ├── orders/ # 订单管理
│ ├── routes/ # 航线管理
│ └── db/ # 数据库连接与封装
│
├── assets/ #（可选）界面图标或图片
├── README.md
└── requirements.txt
```

